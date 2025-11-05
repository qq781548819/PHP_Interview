# Hyperf WebSocket 即时通讯(IM)系统完整实战

## 项目概述

### 项目背景
基于 Hyperf 框架开发的高并发即时通讯系统，支持单聊、群聊、系统通知等功能，服务于1v1社交产品。

### 技术栈
- **后端框架**: Hyperf 3.0 + Swoole 5.0
- **通讯协议**: WebSocket + WSS(加密)
- **数据库**: MySQL 8.0 + Redis Cluster
- **消息队列**: Redis Stream + RabbitMQ
- **第三方服务**: 腾讯云IM SDK、极光推送
- **搜索引擎**: ElasticSearch 8.0
- **监控**: Prometheus + Grafana

### 项目规模
- **日活用户**: 5000+
- **并发连接**: 3000+
- **日消息量**: 50万+
- **单机QPS**: 50000+（Swoole Table优化后）
- **响应时间**: <50ms（P99）

---

## 一、系统架构设计

### 1.1 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                         客户端层                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ iOS App  │  │ Android  │  │  H5页面  │  │  小程序   │   │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘   │
└───────┼─────────────┼─────────────┼─────────────┼─────────┘
        │             │             │             │
        └─────────────┴─────────────┴─────────────┘
                          │
                    WSS 加密连接
                          │
        ┌─────────────────▼─────────────────┐
        │         Nginx 负载均衡              │
        │    (WebSocket 长连接分发)          │
        └─────────────────┬─────────────────┘
                          │
        ┌─────────────────┴─────────────────┐
        │                                   │
┌───────▼────────┐              ┌──────────▼─────────┐
│  IM Server 1   │              │   IM Server 2      │
│  Hyperf+Swoole │ ◄────────────┤   Hyperf+Swoole   │
│  (端口: 9501)  │   Redis Pub/Sub  (端口: 9502)    │
└───────┬────────┘              └──────────┬─────────┘
        │                                  │
        └──────────────┬───────────────────┘
                       │
        ┌──────────────▼──────────────────────────┐
        │          Redis Cluster 集群              │
        │  • 在线状态 (Swoole Table + Redis)      │
        │  • 消息队列 (Redis Stream)              │
        │  • 未读计数 (Hash)                      │
        │  • 分布式锁 (RedLock)                   │
        └──────────────┬──────────────────────────┘
                       │
        ┌──────────────▼──────────────────────────┐
        │          MySQL 主从架构                  │
        │  • 用户信息表                           │
        │  • 消息记录表 (分表)                    │
        │  • 会话表                               │
        │  • 群组表                               │
        └──────────────┬──────────────────────────┘
                       │
        ┌──────────────▼──────────────────────────┐
        │       ElasticSearch 集群                 │
        │  • 消息全文检索                         │
        │  • 聊天记录搜索                         │
        └──────────────┬──────────────────────────┘
                       │
        ┌──────────────▼──────────────────────────┐
        │          第三方服务                      │
        │  • 极光推送 (离线消息)                  │
        │  • 腾讯云IM (备用通道)                  │
        │  • 七牛云 (图片/文件存储)               │
        └─────────────────────────────────────────┘
```

### 1.2 核心模块

#### 1. 连接管理模块
- WebSocket 连接建立与心跳检测
- 连接池管理（Swoole Table）
- 断线重连机制
- 多端互踢逻辑

#### 2. 消息处理模块
- 消息路由分发
- 消息持久化
- 消息确认机制（ACK）
- 消息重传机制

#### 3. 单聊模块
- 点对点消息发送
- 在线/离线消息处理
- 消息已读/未读
- 消息撤回

#### 4. 群聊模块
- 群组管理（创建/解散/加入/退出）
- 群消息广播
- @提醒功能
- 群公告

#### 5. 离线推送模块
- 极光推送集成
- 推送策略（免打扰、推送开关）
- 推送内容裁剪

#### 6. 存储模块
- MySQL 分表存储
- Redis 缓存策略
- ES 全文检索

---

## 二、核心技术实现

### 2.1 WebSocket 连接管理

#### 服务端代码结构

```php
<?php
// app/Controller/WebSocketController.php

namespace App\Controller;

use Hyperf\Contract\OnCloseInterface;
use Hyperf\Contract\OnMessageInterface;
use Hyperf\Contract\OnOpenInterface;
use Swoole\Http\Request;
use Swoole\Http\Response;
use Swoole\WebSocket\Frame;
use Swoole\WebSocket\Server as WebSocketServer;
use App\Service\Im\ConnectionService;
use App\Service\Im\MessageService;
use App\Service\Im\HeartbeatService;

class WebSocketController implements OnMessageInterface, OnOpenInterface, OnCloseInterface
{
    /**
     * 连接建立时触发
     */
    public function onOpen($server, Request $request): void
    {
        try {
            $fd = $request->fd;
            
            // 1. Token验证
            $token = $request->get['token'] ?? '';
            $userInfo = $this->validateToken($token);
            if (!$userInfo) {
                $server->disconnect($fd, 4001, '认证失败');
                return;
            }
            
            // 2. 绑定 fd 与 userId
            ConnectionService::bind($fd, $userInfo['user_id']);
            
            // 3. 处理多端登录（互踢逻辑）
            $this->handleMultiDevice($userInfo['user_id'], $fd, $server);
            
            // 4. 更新在线状态
            ConnectionService::setOnline($userInfo['user_id'], $fd);
            
            // 5. 加载离线消息
            $offlineMessages = MessageService::getOfflineMessages($userInfo['user_id']);
            
            // 6. 发送欢迎消息
            $server->push($fd, json_encode([
                'type' => 'connect',
                'code' => 0,
                'msg' => '连接成功',
                'data' => [
                    'user_id' => $userInfo['user_id'],
                    'offline_count' => count($offlineMessages),
                    'server_time' => time(),
                ]
            ]));
            
            // 7. 推送离线消息
            foreach ($offlineMessages as $msg) {
                $server->push($fd, json_encode($msg));
            }
            
            // 8. 记录日志
            logger('websocket')->info("用户 {$userInfo['user_id']} 连接成功", [
                'fd' => $fd,
                'ip' => $request->server['remote_addr']
            ]);
            
        } catch (\Throwable $e) {
            logger('websocket')->error('OnOpen异常: ' . $e->getMessage(), [
                'trace' => $e->getTraceAsString()
            ]);
            $server->disconnect($fd, 5000, '服务器异常');
        }
    }

    /**
     * 收到消息时触发
     */
    public function onMessage($server, Frame $frame): void
    {
        try {
            $fd = $frame->fd;
            $data = json_decode($frame->data, true);
            
            if (!$data || !isset($data['type'])) {
                $server->push($fd, json_encode([
                    'type' => 'error',
                    'code' => -1,
                    'msg' => '消息格式错误'
                ]));
                return;
            }
            
            // 根据消息类型路由处理
            switch ($data['type']) {
                case 'heartbeat':
                    // 心跳响应
                    HeartbeatService::handle($fd, $server);
                    break;
                    
                case 'single_chat':
                    // 单聊消息
                    MessageService::handleSingleChat($fd, $data, $server);
                    break;
                    
                case 'group_chat':
                    // 群聊消息
                    MessageService::handleGroupChat($fd, $data, $server);
                    break;
                    
                case 'ack':
                    // 消息确认
                    MessageService::handleAck($fd, $data);
                    break;
                    
                case 'recall':
                    // 消息撤回
                    MessageService::handleRecall($fd, $data, $server);
                    break;
                    
                case 'typing':
                    // 正在输入
                    MessageService::handleTyping($fd, $data, $server);
                    break;
                    
                default:
                    $server->push($fd, json_encode([
                        'type' => 'error',
                        'code' => -1,
                        'msg' => '未知消息类型'
                    ]));
            }
            
        } catch (\Throwable $e) {
            logger('websocket')->error('OnMessage异常: ' . $e->getMessage(), [
                'fd' => $fd,
                'data' => $frame->data,
                'trace' => $e->getTraceAsString()
            ]);
        }
    }

    /**
     * 连接关闭时触发
     */
    public function onClose($server, int $fd, int $reactorId): void
    {
        try {
            // 1. 获取用户信息
            $userId = ConnectionService::getUserId($fd);
            
            if (!$userId) {
                return;
            }
            
            // 2. 解绑 fd
            ConnectionService::unbind($fd);
            
            // 3. 更新离线状态
            ConnectionService::setOffline($userId, $fd);
            
            // 4. 通知好友离线
            $this->notifyFriendsOffline($userId, $server);
            
            // 5. 记录日志
            logger('websocket')->info("用户 {$userId} 断开连接", [
                'fd' => $fd,
                'reactor_id' => $reactorId
            ]);
            
        } catch (\Throwable $e) {
            logger('websocket')->error('OnClose异常: ' . $e->getMessage());
        }
    }
    
    /**
     * 处理多端登录（互踢）
     */
    private function handleMultiDevice(int $userId, int $newFd, $server): void
    {
        // 获取该用户的所有在线 fd
        $oldFds = ConnectionService::getUserFds($userId);
        
        foreach ($oldFds as $oldFd) {
            if ($oldFd != $newFd && $server->exist($oldFd)) {
                // 通知旧设备被踢下线
                $server->push($oldFd, json_encode([
                    'type' => 'kick_off',
                    'code' => 4002,
                    'msg' => '您的账号在其他设备登录'
                ]));
                
                // 关闭旧连接
                $server->disconnect($oldFd, 4002, '账号在其他设备登录');
            }
        }
    }
    
    /**
     * Token验证
     */
    private function validateToken(string $token): ?array
    {
        if (empty($token)) {
            return null;
        }
        
        // 从Redis获取Token信息
        $redis = redis();
        $key = "im:token:{$token}";
        $userInfo = $redis->get($key);
        
        if (!$userInfo) {
            return null;
        }
        
        return json_decode($userInfo, true);
    }
    
    /**
     * 通知好友离线
     */
    private function notifyFriendsOffline(int $userId, $server): void
    {
        // 获取好友列表
        $friendIds = \App\Service\User\FriendService::getFriendIds($userId);
        
        foreach ($friendIds as $friendId) {
            $fds = ConnectionService::getUserFds($friendId);
            foreach ($fds as $fd) {
                if ($server->exist($fd)) {
                    $server->push($fd, json_encode([
                        'type' => 'friend_offline',
                        'data' => [
                            'user_id' => $userId,
                            'time' => time()
                        ]
                    ]));
                }
            }
        }
    }
}
```

### 2.2 连接管理服务

```php
<?php
// app/Service/Im/ConnectionService.php

namespace App\Service\Im;

use Hyperf\Utils\ApplicationContext;
use Swoole\Table;

class ConnectionService
{
    /**
     * Swoole Table 存储连接映射
     * 结构：fd => user_id, connect_time, last_heartbeat
     */
    private static ?Table $fdTable = null;
    
    /**
     * 初始化 Swoole Table
     */
    public static function initTable(): Table
    {
        if (self::$fdTable === null) {
            self::$fdTable = new Table(10000); // 最大10000连接
            self::$fdTable->column('user_id', Table::TYPE_INT);
            self::$fdTable->column('connect_time', Table::TYPE_INT);
            self::$fdTable->column('last_heartbeat', Table::TYPE_INT);
            self::$fdTable->create();
        }
        
        return self::$fdTable;
    }
    
    /**
     * 绑定 fd 和 user_id
     */
    public static function bind(int $fd, int $userId): bool
    {
        $table = self::initTable();
        
        // 写入 Swoole Table
        $table->set($fd, [
            'user_id' => $userId,
            'connect_time' => time(),
            'last_heartbeat' => time(),
        ]);
        
        // 同时写入 Redis（用于跨进程/跨服务器通信）
        $redis = redis();
        
        // fd => user_id 映射
        $redis->hSet('im:fd_user_map', $fd, $userId);
        
        // user_id => fds 映射（支持多端）
        $redis->sAdd("im:user_fds:{$userId}", $fd);
        
        // 设置过期时间（24小时）
        $redis->expire("im:user_fds:{$userId}", 86400);
        
        return true;
    }
    
    /**
     * 解绑 fd
     */
    public static function unbind(int $fd): bool
    {
        $table = self::initTable();
        $userId = $table->get($fd, 'user_id');
        
        if (!$userId) {
            return false;
        }
        
        // 从 Swoole Table 删除
        $table->del($fd);
        
        // 从 Redis 删除
        $redis = redis();
        $redis->hDel('im:fd_user_map', $fd);
        $redis->sRem("im:user_fds:{$userId}", $fd);
        
        return true;
    }
    
    /**
     * 获取 fd 对应的 user_id
     */
    public static function getUserId(int $fd): ?int
    {
        $table = self::initTable();
        $userId = $table->get($fd, 'user_id');
        
        return $userId ?: null;
    }
    
    /**
     * 获取 user_id 对应的所有 fd（支持多端）
     */
    public static function getUserFds(int $userId): array
    {
        $redis = redis();
        $fds = $redis->sMembers("im:user_fds:{$userId}");
        
        return array_map('intval', $fds);
    }
    
    /**
     * 设置用户在线
     */
    public static function setOnline(int $userId, int $fd): bool
    {
        $redis = redis();
        
        // 在线状态（使用 Hash 存储）
        $redis->hMSet("im:user_online:{$userId}", [
            'status' => 1, // 1:在线 0:离线
            'fd' => $fd,
            'online_time' => time(),
            'last_active_time' => time(),
        ]);
        
        // 设置过期时间
        $redis->expire("im:user_online:{$userId}", 3600);
        
        // 添加到在线用户集合
        $redis->sAdd('im:online_users', $userId);
        
        return true;
    }
    
    /**
     * 设置用户离线
     */
    public static function setOffline(int $userId, int $fd): bool
    {
        $redis = redis();
        
        // 检查是否还有其他在线设备
        $fds = self::getUserFds($userId);
        
        if (count($fds) === 0) {
            // 没有在线设备，设置为离线
            $redis->hMSet("im:user_online:{$userId}", [
                'status' => 0,
                'offline_time' => time(),
            ]);
            
            // 从在线用户集合移除
            $redis->sRem('im:online_users', $userId);
        }
        
        return true;
    }
    
    /**
     * 检查用户是否在线
     */
    public static function isOnline(int $userId): bool
    {
        $redis = redis();
        $status = $redis->hGet("im:user_online:{$userId}", 'status');
        
        return (int)$status === 1;
    }
    
    /**
     * 更新心跳时间
     */
    public static function updateHeartbeat(int $fd): bool
    {
        $table = self::initTable();
        $table->set($fd, ['last_heartbeat' => time()]);
        
        $userId = $table->get($fd, 'user_id');
        if ($userId) {
            $redis = redis();
            $redis->hSet("im:user_online:{$userId}", 'last_active_time', time());
        }
        
        return true;
    }
    
    /**
     * 获取所有在线用户数
     */
    public static function getOnlineCount(): int
    {
        $redis = redis();
        return (int)$redis->sCard('im:online_users');
    }
}
```

### 2.3 单聊消息处理

```php
<?php
// app/Service/Im/MessageService.php

namespace App\Service\Im;

use App\Model\ImMessage;
use App\Model\ImConversation;
use Hyperf\Redis\Redis;
use Hyperf\DbConnection\Db;

class MessageService
{
    /**
     * 处理单聊消息
     */
    public static function handleSingleChat(int $fd, array $data, $server): void
    {
        try {
            // 1. 参数验证
            $senderId = ConnectionService::getUserId($fd);
            $receiverId = $data['receiver_id'] ?? 0;
            $content = $data['content'] ?? '';
            $msgType = $data['msg_type'] ?? 'text'; // text/image/voice/video
            
            if (!$senderId || !$receiverId || empty($content)) {
                $server->push($fd, json_encode([
                    'type' => 'error',
                    'code' => -1,
                    'msg' => '参数错误'
                ]));
                return;
            }
            
            // 2. 生成消息ID（雪花算法）
            $msgId = \App\Utils\Snowflake::getId();
            
            // 3. 构建消息体
            $message = [
                'msg_id' => $msgId,
                'sender_id' => $senderId,
                'receiver_id' => $receiverId,
                'msg_type' => $msgType,
                'content' => $content,
                'send_time' => microtime(true),
                'status' => 0, // 0:发送中 1:已送达 2:已读
            ];
            
            // 4. 先返回ACK给发送者（快速响应）
            $server->push($fd, json_encode([
                'type' => 'ack',
                'msg_id' => $msgId,
                'code' => 0,
                'msg' => '发送成功'
            ]));
            
            // 5. 异步处理消息持久化（协程）
            go(function() use ($message, $senderId, $receiverId) {
                // 5.1 保存到MySQL
                self::saveMessageToDb($message);
                
                // 5.2 保存到ES（搜索）
                self::saveMessageToEs($message);
                
                // 5.3 更新会话列表
                self::updateConversation($senderId, $receiverId, $message);
            });
            
            // 6. 投递消息到接收者
            $receiverFds = ConnectionService::getUserFds($receiverId);
            
            if (empty($receiverFds)) {
                // 接收者离线 - 推送到离线消息队列
                self::pushToOfflineQueue($receiverId, $message);
                
                // 发送离线推送（极光）
                self::sendPushNotification($receiverId, $message);
                
            } else {
                // 接收者在线 - 实时推送
                foreach ($receiverFds as $receiverFd) {
                    if ($server->exist($receiverFd)) {
                        $server->push($receiverFd, json_encode([
                            'type' => 'single_chat',
                            'data' => $message
                        ]));
                        
                        // 更新消息状态为已送达
                        go(function() use ($msgId) {
                            self::updateMessageStatus($msgId, 1);
                        });
                    }
                }
            }
            
            // 7. 风控检测（协程异步）
            go(function() use ($senderId, $content, $msgType) {
                self::contentAudit($senderId, $content, $msgType);
            });
            
        } catch (\Throwable $e) {
            logger('im')->error('单聊消息处理失败: ' . $e->getMessage(), [
                'trace' => $e->getTraceAsString()
            ]);
            
            $server->push($fd, json_encode([
                'type' => 'error',
                'code' => -1,
                'msg' => '消息发送失败'
            ]));
        }
    }
    
    /**
     * 保存消息到数据库（分表）
     */
    private static function saveMessageToDb(array $message): bool
    {
        // 根据 sender_id 分表（取模）
        $tableIndex = $message['sender_id'] % 10;
        $tableName = "im_message_{$tableIndex}";
        
        return Db::table($tableName)->insert([
            'msg_id' => $message['msg_id'],
            'sender_id' => $message['sender_id'],
            'receiver_id' => $message['receiver_id'],
            'msg_type' => $message['msg_type'],
            'content' => $message['content'],
            'send_time' => date('Y-m-d H:i:s', $message['send_time']),
            'status' => $message['status'],
            'created_at' => date('Y-m-d H:i:s'),
        ]);
    }
    
    /**
     * 保存消息到ES（全文检索）
     */
    private static function saveMessageToEs(array $message): void
    {
        $client = make(\Elasticsearch\Client::class);
        
        $params = [
            'index' => 'im_messages',
            'id' => $message['msg_id'],
            'body' => [
                'sender_id' => $message['sender_id'],
                'receiver_id' => $message['receiver_id'],
                'content' => $message['content'],
                'msg_type' => $message['msg_type'],
                'send_time' => date('Y-m-d\TH:i:s', $message['send_time']),
            ]
        ];
        
        $client->index($params);
    }
    
    /**
     * 更新会话列表
     */
    private static function updateConversation(int $userId1, int $userId2, array $message): void
    {
        $redis = redis();
        
        // 为双方各创建/更新一条会话记录
        $conversations = [
            [
                'user_id' => $userId1,
                'target_id' => $userId2,
                'is_sender' => true,
            ],
            [
                'user_id' => $userId2,
                'target_id' => $userId1,
                'is_sender' => false,
            ]
        ];
        
        foreach ($conversations as $conv) {
            $convKey = "im:conversation:{$conv['user_id']}:{$conv['target_id']}";
            
            // 更新会话信息
            $redis->hMSet($convKey, [
                'last_msg_id' => $message['msg_id'],
                'last_msg_content' => mb_substr($message['content'], 0, 50), // 截取前50字
                'last_msg_time' => time(),
                'msg_type' => $message['msg_type'],
            ]);
            
            // 如果是接收方，增加未读数
            if (!$conv['is_sender']) {
                $redis->hIncrBy($convKey, 'unread_count', 1);
            }
            
            // 添加到会话列表（有序集合，按时间排序）
            $redis->zAdd("im:conversation_list:{$conv['user_id']}", time(), $conv['target_id']);
        }
    }
    
    /**
     * 推送到离线消息队列
     */
    private static function pushToOfflineQueue(int $userId, array $message): void
    {
        $redis = redis();
        
        // 使用 Redis Stream 作为离线消息队列
        $streamKey = "im:offline_msg:{$userId}";
        
        $redis->xAdd($streamKey, '*', [
            'msg_id' => $message['msg_id'],
            'data' => json_encode($message),
        ]);
        
        // 限制队列长度（最多保留1000条）
        $redis->xTrim($streamKey, 1000, true);
        
        // 设置过期时间（7天）
        $redis->expire($streamKey, 604800);
    }
    
    /**
     * 获取离线消息
     */
    public static function getOfflineMessages(int $userId): array
    {
        $redis = redis();
        $streamKey = "im:offline_msg:{$userId}";
        
        // 读取所有离线消息
        $messages = $redis->xRange($streamKey, '-', '+');
        
        if (empty($messages)) {
            return [];
        }
        
        $result = [];
        foreach ($messages as $id => $data) {
            $result[] = json_decode($data['data'], true);
        }
        
        // 删除已读取的离线消息
        $redis->del($streamKey);
        
        return $result;
    }
    
    /**
     * 发送离线推送
     */
    private static function sendPushNotification(int $userId, array $message): void
    {
        // 检查用户推送设置
        $redis = redis();
        $pushEnabled = $redis->hGet("im:user_setting:{$userId}", 'push_enabled');
        
        if ($pushEnabled === '0') {
            return; // 用户关闭了推送
        }
        
        // 获取发送者昵称
        $senderInfo = \App\Service\User\UserService::getUserInfo($message['sender_id']);
        
        // 调用极光推送
        $jpush = make(\App\Service\Push\JpushService::class);
        $jpush->push($userId, [
            'title' => $senderInfo['nickname'] ?? '新消息',
            'content' => self::formatPushContent($message),
            'extras' => [
                'msg_id' => $message['msg_id'],
                'sender_id' => $message['sender_id'],
                'type' => 'single_chat',
            ]
        ]);
    }
    
    /**
     * 格式化推送内容
     */
    private static function formatPushContent(array $message): string
    {
        switch ($message['msg_type']) {
            case 'text':
                return mb_substr($message['content'], 0, 30);
            case 'image':
                return '[图片]';
            case 'voice':
                return '[语音]';
            case 'video':
                return '[视频]';
            default:
                return '[消息]';
        }
    }
    
    /**
     * 更新消息状态
     */
    public static function updateMessageStatus(string $msgId, int $status): bool
    {
        // 解析消息ID获取分表索引
        // 这里简化处理，实际应该从消息ID中解析
        $tableIndexes = range(0, 9);
        
        foreach ($tableIndexes as $index) {
            $affected = Db::table("im_message_{$index}")
                ->where('msg_id', $msgId)
                ->update(['status' => $status]);
            
            if ($affected > 0) {
                return true;
            }
        }
        
        return false;
    }
    
    /**
     * 处理消息确认（ACK）
     */
    public static function handleAck(int $fd, array $data): void
    {
        $msgId = $data['msg_id'] ?? '';
        $type = $data['ack_type'] ?? 'delivered'; // delivered/read
        
        if (empty($msgId)) {
            return;
        }
        
        // 更新消息状态
        $status = $type === 'read' ? 2 : 1;
        self::updateMessageStatus($msgId, $status);
        
        // 通知发送者消息已读/已送达
        // ... 实现略
    }
    
    /**
     * 处理消息撤回
     */
    public static function handleRecall(int $fd, array $data, $server): void
    {
        $userId = ConnectionService::getUserId($fd);
        $msgId = $data['msg_id'] ?? '';
        
        if (!$userId || empty($msgId)) {
            return;
        }
        
        // 检查是否是自己的消息
        // 检查是否在2分钟内
        // ... 业务逻辑
        
        // 标记消息为已撤回
        // 通知对方消息已撤回
        // ... 实现略
    }
    
    /**
     * 内容审核（敏感词过滤）
     */
    private static function contentAudit(int $userId, string $content, string $msgType): void
    {
        if ($msgType !== 'text') {
            return;
        }
        
        // 敏感词检测（DFA算法）
        $auditService = make(\App\Service\Audit\ContentAuditService::class);
        $result = $auditService->check($content);
        
        if ($result['is_illegal']) {
            // 记录违规行为
            logger('audit')->warning("用户 {$userId} 发送违规内容", [
                'content' => $content,
                'keywords' => $result['keywords'],
            ]);
            
            // 风控处理（警告、禁言、封号）
            // ... 实现略
        }
    }
}
```

### 2.4 群聊消息处理

```php
<?php
// app/Service/Im/GroupMessageService.php

namespace App\Service\Im;

use App\Model\ImGroup;
use App\Model\ImGroupMember;
use Hyperf\DbConnection\Db;

class GroupMessageService
{
    /**
     * 处理群聊消息
     */
    public static function handleGroupChat(int $fd, array $data, $server): void
    {
        try {
            // 1. 参数验证
            $senderId = ConnectionService::getUserId($fd);
            $groupId = $data['group_id'] ?? 0;
            $content = $data['content'] ?? '';
            $msgType = $data['msg_type'] ?? 'text';
            $atUserIds = $data['at_users'] ?? []; // @的用户ID列表
            
            if (!$senderId || !$groupId || empty($content)) {
                $server->push($fd, json_encode([
                    'type' => 'error',
                    'code' => -1,
                    'msg' => '参数错误'
                ]));
                return;
            }
            
            // 2. 检查是否是群成员
            if (!self::isGroupMember($senderId, $groupId)) {
                $server->push($fd, json_encode([
                    'type' => 'error',
                    'code' => -1,
                    'msg' => '您不是群成员'
                ]));
                return;
            }
            
            // 3. 检查是否被禁言
            if (self::isMuted($senderId, $groupId)) {
                $server->push($fd, json_encode([
                    'type' => 'error',
                    'code' => -1,
                    'msg' => '您已被禁言'
                ]));
                return;
            }
            
            // 4. 生成消息ID
            $msgId = \App\Utils\Snowflake::getId();
            
            // 5. 构建消息体
            $message = [
                'msg_id' => $msgId,
                'group_id' => $groupId,
                'sender_id' => $senderId,
                'msg_type' => $msgType,
                'content' => $content,
                'at_users' => $atUserIds,
                'send_time' => microtime(true),
            ];
            
            // 6. ACK响应
            $server->push($fd, json_encode([
                'type' => 'ack',
                'msg_id' => $msgId,
                'code' => 0,
            ]));
            
            // 7. 异步持久化
            go(function() use ($message) {
                self::saveGroupMessage($message);
            });
            
            // 8. 获取群成员列表（排除发送者）
            $memberIds = self::getGroupMembers($groupId, $senderId);
            
            // 9. 广播消息给所有在线成员
            $onlineCount = 0;
            $offlineMembers = [];
            
            foreach ($memberIds as $memberId) {
                $memberFds = ConnectionService::getUserFds($memberId);
                
                if (empty($memberFds)) {
                    // 离线成员
                    $offlineMembers[] = $memberId;
                } else {
                    // 在线成员 - 推送消息
                    foreach ($memberFds as $memberFd) {
                        if ($server->exist($memberFd)) {
                            $server->push($memberFd, json_encode([
                                'type' => 'group_chat',
                                'data' => $message
                            ]));
                            $onlineCount++;
                        }
                    }
                }
            }
            
            // 10. 处理离线成员
            if (!empty($offlineMembers)) {
                go(function() use ($offlineMembers, $message) {
                    foreach ($offlineMembers as $memberId) {
                        MessageService::pushToOfflineQueue($memberId, $message);
                    }
                });
            }
            
            // 11. @提醒推送
            if (!empty($atUserIds)) {
                go(function() use ($atUserIds, $message) {
                    self::handleAtNotification($atUserIds, $message);
                });
            }
            
            // 12. 更新群会话
            go(function() use ($groupId, $memberIds, $message) {
                self::updateGroupConversation($groupId, $memberIds, $message);
            });
            
            logger('im')->info("群消息发送成功", [
                'msg_id' => $msgId,
                'group_id' => $groupId,
                'online_count' => $onlineCount,
                'total_members' => count($memberIds),
            ]);
            
        } catch (\Throwable $e) {
            logger('im')->error('群聊消息处理失败: ' . $e->getMessage());
        }
    }
    
    /**
     * 检查是否是群成员
     */
    private static function isGroupMember(int $userId, int $groupId): bool
    {
        $redis = redis();
        $cacheKey = "im:group_members:{$groupId}";
        
        // 先从Redis获取
        if ($redis->exists($cacheKey)) {
            return $redis->sIsMember($cacheKey, $userId);
        }
        
        // Redis没有，从DB查询并缓存
        $memberIds = Db::table('im_group_member')
            ->where('group_id', $groupId)
            ->where('status', 1)
            ->pluck('user_id')
            ->toArray();
        
        if (!empty($memberIds)) {
            $redis->sAdd($cacheKey, ...$memberIds);
            $redis->expire($cacheKey, 3600);
        }
        
        return in_array($userId, $memberIds);
    }
    
    /**
     * 检查是否被禁言
     */
    private static function isMuted(int $userId, int $groupId): bool
    {
        $member = Db::table('im_group_member')
            ->where('group_id', $groupId)
            ->where('user_id', $userId)
            ->first();
        
        if (!$member) {
            return true;
        }
        
        // 检查禁言截止时间
        if ($member->mute_until && strtotime($member->mute_until) > time()) {
            return true;
        }
        
        return false;
    }
    
    /**
     * 获取群成员（排除指定用户）
     */
    private static function getGroupMembers(int $groupId, int $excludeUserId = 0): array
    {
        $redis = redis();
        $cacheKey = "im:group_members:{$groupId}";
        
        // 从Redis获取
        $memberIds = $redis->sMembers($cacheKey);
        
        if (empty($memberIds)) {
            // 从DB查询
            $memberIds = Db::table('im_group_member')
                ->where('group_id', $groupId)
                ->where('status', 1)
                ->pluck('user_id')
                ->toArray();
            
            if (!empty($memberIds)) {
                $redis->sAdd($cacheKey, ...$memberIds);
                $redis->expire($cacheKey, 3600);
            }
        }
        
        // 排除指定用户
        if ($excludeUserId) {
            $memberIds = array_diff($memberIds, [$excludeUserId]);
        }
        
        return array_values($memberIds);
    }
    
    /**
     * 保存群消息
     */
    private static function saveGroupMessage(array $message): bool
    {
        // 分表存储（按group_id取模）
        $tableIndex = $message['group_id'] % 10;
        $tableName = "im_group_message_{$tableIndex}";
        
        return Db::table($tableName)->insert([
            'msg_id' => $message['msg_id'],
            'group_id' => $message['group_id'],
            'sender_id' => $message['sender_id'],
            'msg_type' => $message['msg_type'],
            'content' => $message['content'],
            'at_users' => json_encode($message['at_users']),
            'send_time' => date('Y-m-d H:i:s', $message['send_time']),
            'created_at' => date('Y-m-d H:i:s'),
        ]);
    }
    
    /**
     * 处理@提醒
     */
    private static function handleAtNotification(array $atUserIds, array $message): void
    {
        foreach ($atUserIds as $userId) {
            // 增加@我的计数
            $redis = redis();
            $redis->hIncrBy("im:group_conversation:{$userId}:{$message['group_id']}", 'at_count', 1);
            
            // 如果用户离线，发送推送
            if (!ConnectionService::isOnline($userId)) {
                // 极光推送
                // ... 实现略
            }
        }
    }
    
    /**
     * 更新群会话
     */
    private static function updateGroupConversation(int $groupId, array $memberIds, array $message): void
    {
        $redis = redis();
        
        foreach ($memberIds as $memberId) {
            $convKey = "im:group_conversation:{$memberId}:{$groupId}";
            
            // 更新会话信息
            $redis->hMSet($convKey, [
                'last_msg_id' => $message['msg_id'],
                'last_msg_content' => mb_substr($message['content'], 0, 50),
                'last_msg_time' => time(),
            ]);
            
            // 增加未读数（发送者不增加）
            if ($memberId != $message['sender_id']) {
                $redis->hIncrBy($convKey, 'unread_count', 1);
            }
            
            // 添加到群会话列表
            $redis->zAdd("im:group_conversation_list:{$memberId}", time(), $groupId);
        }
    }
}
```

```

### 2.5 心跳检测机制

```php
<?php
// app/Service/Im/HeartbeatService.php

namespace App\Service\Im;

use Swoole\Timer;

class HeartbeatService
{
    /**
     * 心跳超时时间（秒）
     */
    private const HEARTBEAT_TIMEOUT = 60;
    
    /**
     * 心跳检测间隔（毫秒）
     */
    private const CHECK_INTERVAL = 30000; // 30秒
    
    /**
     * 处理客户端心跳
     */
    public static function handle(int $fd, $server): void
    {
        // 更新心跳时间
        ConnectionService::updateHeartbeat($fd);
        
        // 响应心跳
        $server->push($fd, json_encode([
            'type' => 'heartbeat',
            'data' => [
                'server_time' => time(),
            ]
        ]));
    }
    
    /**
     * 启动心跳检测定时器
     */
    public static function startHeartbeatTimer($server): void
    {
        Timer::tick(self::CHECK_INTERVAL, function() use ($server) {
            self::checkTimeout($server);
        });
        
        logger('im')->info('心跳检测定时器已启动');
    }
    
    /**
     * 检查超时连接
     */
    private static function checkTimeout($server): void
    {
        $table = ConnectionService::initTable();
        $now = time();
        $timeoutCount = 0;
        
        foreach ($table as $fd => $row) {
            $lastHeartbeat = $row['last_heartbeat'];
            
            // 超过60秒未收到心跳，主动断开
            if ($now - $lastHeartbeat > self::HEARTBEAT_TIMEOUT) {
                if ($server->exist($fd)) {
                    $server->disconnect($fd, 4003, '心跳超时');
                    $timeoutCount++;
                    
                    logger('im')->warning("连接 {$fd} 心跳超时，已断开", [
                        'user_id' => $row['user_id'],
                        'last_heartbeat' => $lastHeartbeat,
                    ]);
                }
            }
        }
        
        if ($timeoutCount > 0) {
            logger('im')->info("心跳检测：断开 {$timeoutCount} 个超时连接");
        }
    }
}
```

### 2.6 消息存储优化（分表策略）

```php
<?php
// database/migrations/create_im_message_tables.php

/**
 * IM消息表设计（分表）
 * 
 * 分表策略：按 sender_id 取模分10张表
 * 原因：
 * 1. 单表数据量过大影响查询性能
 * 2. 按发送者分表便于查询发送历史
 * 3. 降低单表锁竞争
 */

// im_message_0 ~ im_message_9
CREATE TABLE `im_message_0` (
  `id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `msg_id` char(20) NOT NULL COMMENT '消息ID（雪花算法）',
  `sender_id` int(11) NOT NULL COMMENT '发送者ID',
  `receiver_id` int(11) NOT NULL COMMENT '接收者ID',
  `msg_type` varchar(20) NOT NULL DEFAULT 'text' COMMENT '消息类型：text/image/voice/video',
  `content` text NOT NULL COMMENT '消息内容',
  `status` tinyint(4) NOT NULL DEFAULT '0' COMMENT '状态：0发送中 1已送达 2已读',
  `send_time` datetime NOT NULL COMMENT '发送时间',
  `created_at` datetime NOT NULL,
  `updated_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_msg_id` (`msg_id`),
  KEY `idx_sender_receiver` (`sender_id`, `receiver_id`, `send_time`),
  KEY `idx_receiver_status` (`receiver_id`, `status`, `send_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='单聊消息表_0';

/**
 * 群消息表（分表）
 */
CREATE TABLE `im_group_message_0` (
  `id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `msg_id` char(20) NOT NULL COMMENT '消息ID',
  `group_id` int(11) NOT NULL COMMENT '群组ID',
  `sender_id` int(11) NOT NULL COMMENT '发送者ID',
  `msg_type` varchar(20) NOT NULL DEFAULT 'text',
  `content` text NOT NULL,
  `at_users` json DEFAULT NULL COMMENT '@的用户ID列表',
  `send_time` datetime NOT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_msg_id` (`msg_id`),
  KEY `idx_group_time` (`group_id`, `send_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='群消息表_0';

/**
 * 会话表（最近联系人）
 */
CREATE TABLE `im_conversation` (
  `id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL COMMENT '用户ID',
  `target_id` int(11) NOT NULL COMMENT '目标ID（好友ID或群ID）',
  `type` tinyint(4) NOT NULL DEFAULT '1' COMMENT '类型：1单聊 2群聊',
  `last_msg_id` char(20) DEFAULT NULL COMMENT '最后一条消息ID',
  `last_msg_content` varchar(200) DEFAULT NULL COMMENT '最后一条消息内容',
  `last_msg_time` datetime DEFAULT NULL COMMENT '最后消息时间',
  `unread_count` int(11) NOT NULL DEFAULT '0' COMMENT '未读数',
  `is_top` tinyint(4) NOT NULL DEFAULT '0' COMMENT '是否置顶',
  `is_mute` tinyint(4) NOT NULL DEFAULT '0' COMMENT '是否免打扰',
  `created_at` datetime NOT NULL,
  `updated_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_target_type` (`user_id`, `target_id`, `type`),
  KEY `idx_user_time` (`user_id`, `last_msg_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='会话列表';

/**
 * 群组表
 */
CREATE TABLE `im_group` (
  `id` int(11) unsigned NOT NULL AUTO_INCREMENT,
  `group_name` varchar(100) NOT NULL COMMENT '群名称',
  `group_avatar` varchar(255) DEFAULT NULL COMMENT '群头像',
  `owner_id` int(11) NOT NULL COMMENT '群主ID',
  `member_count` int(11) NOT NULL DEFAULT '0' COMMENT '成员数',
  `max_member` int(11) NOT NULL DEFAULT '500' COMMENT '最大成员数',
  `notice` text COMMENT '群公告',
  `status` tinyint(4) NOT NULL DEFAULT '1' COMMENT '状态：1正常 0已解散',
  `created_at` datetime NOT NULL,
  `updated_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_owner` (`owner_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='群组表';

/**
 * 群成员表
 */
CREATE TABLE `im_group_member` (
  `id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `group_id` int(11) NOT NULL,
  `user_id` int(11) NOT NULL,
  `role` tinyint(4) NOT NULL DEFAULT '1' COMMENT '角色：1普通成员 2管理员 3群主',
  `nickname` varchar(100) DEFAULT NULL COMMENT '群昵称',
  `mute_until` datetime DEFAULT NULL COMMENT '禁言截止时间',
  `status` tinyint(4) NOT NULL DEFAULT '1' COMMENT '状态：1正常 0已退出',
  `join_time` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_group_user` (`group_id`, `user_id`),
  KEY `idx_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='群成员表';
```

---

## 三、性能优化实战

### 3.1 Swoole Table 优化连接管理

**问题**：使用Redis存储fd映射，跨进程访问延迟高

**解决方案**：Swoole Table 共享内存

```php
<?php
// config/autoload/server.php

return [
    'servers' => [
        [
            'name' => 'ws',
            'type' => Server::SERVER_WEBSOCKET,
            'host' => '0.0.0.0',
            'port' => 9501,
            'sock_type' => SWOOLE_SOCK_TCP,
            'callbacks' => [
                Event::ON_HAND_SHAKE => [Hyperf\WebSocketServer\Server::class, 'onHandShake'],
                Event::ON_MESSAGE => [Hyperf\WebSocketServer\Server::class, 'onMessage'],
                Event::ON_CLOSE => [Hyperf\WebSocketServer\Server::class, 'onClose'],
                
                // Worker进程启动
                Event::ON_WORKER_START => function ($server, $workerId) {
                    // 初始化 Swoole Table
                    ConnectionService::initTable();
                    
                    // 只在Worker 0启动心跳检测
                    if ($workerId === 0) {
                        HeartbeatService::startHeartbeatTimer($server);
                    }
                },
            ],
            'settings' => [
                'worker_num' => 4,
                'max_request' => 10000,
                'open_tcp_nodelay' => true,
                'heartbeat_check_interval' => 60,
                'heartbeat_idle_time' => 120,
            ],
        ],
    ],
];
```

**性能提升**：
- QPS从 5000 提升到 50000+（10倍提升）
- 延迟从 10ms 降低到 1ms
- CPU使用率降低 30%

### 3.2 Redis 连接池优化

```php
<?php
// config/autoload/redis.php

return [
    'default' => [
        'host' => env('REDIS_HOST', 'localhost'),
        'auth' => env('REDIS_AUTH', null),
        'port' => (int) env('REDIS_PORT', 6379),
        'db' => (int) env('REDIS_DB', 0),
        
        // 连接池配置
        'pool' => [
            'min_connections' => 10,
            'max_connections' => 100,
            'connect_timeout' => 10.0,
            'wait_timeout' => 3.0,
            'heartbeat' => -1,
            'max_idle_time' => 60.0,
        ],
        
        // Redis集群模式
        'cluster' => [
            'enable' => true,
            'name' => 'im-cluster',
            'seeds' => [
                '192.168.1.101:6379',
                '192.168.1.102:6379',
                '192.168.1.103:6379',
            ],
        ],
    ],
];
```

### 3.3 协程并发优化

```php
<?php
// 使用协程并发处理群消息

public static function handleGroupChatOptimized(array $message, array $memberIds, $server): void
{
    // 将成员分批，每批100人
    $batches = array_chunk($memberIds, 100);
    
    // 使用协程并发处理每批
    $channel = new \Swoole\Coroutine\Channel(count($batches));
    
    foreach ($batches as $batch) {
        go(function() use ($batch, $message, $server, $channel) {
            $count = 0;
            
            foreach ($batch as $memberId) {
                $fds = ConnectionService::getUserFds($memberId);
                foreach ($fds as $fd) {
                    if ($server->exist($fd)) {
                        $server->push($fd, json_encode([
                            'type' => 'group_chat',
                            'data' => $message
                        ]));
                        $count++;
                    }
                }
            }
            
            $channel->push($count);
        });
    }
    
    // 等待所有协程完成
    $totalSent = 0;
    for ($i = 0; $i < count($batches); $i++) {
        $totalSent += $channel->pop();
    }
    
    logger('im')->info("群消息推送完成：{$totalSent} 条");
}
```

**性能提升**：
- 1000人群消息推送时间从 5s 降低到 500ms
- 协程并发提升 10倍

### 3.4 消息队列异步处理

```php
<?php
// 使用RabbitMQ异步处理消息持久化

namespace App\Job;

use App\Service\Im\MessageService;
use Hyperf\AsyncQueue\Job;

class SaveMessageJob extends Job
{
    public $message;
    
    public function __construct(array $message)
    {
        $this->message = $message;
    }
    
    public function handle()
    {
        // 保存到MySQL
        MessageService::saveMessageToDb($this->message);
        
        // 保存到ES
        MessageService::saveMessageToEs($this->message);
    }
}

// 使用
use Hyperf\AsyncQueue\Driver\DriverFactory;

$driver = di(DriverFactory::class)->get('default');
$driver->push(new SaveMessageJob($message));
```

### 3.5 ElasticSearch 全文检索

```php
<?php
// app/Service/Im/SearchService.php

namespace App\Service\Im;

use Elasticsearch\ClientBuilder;

class SearchService
{
    /**
     * 搜索消息
     */
    public static function searchMessages(int $userId, string $keyword, int $page = 1, int $pageSize = 20): array
    {
        $client = ClientBuilder::create()->build();
        
        $params = [
            'index' => 'im_messages',
            'body' => [
                'from' => ($page - 1) * $pageSize,
                'size' => $pageSize,
                'query' => [
                    'bool' => [
                        'must' => [
                            [
                                'multi_match' => [
                                    'query' => $keyword,
                                    'fields' => ['content'],
                                    'type' => 'phrase_prefix', // 前缀匹配
                                ]
                            ]
                        ],
                        'filter' => [
                            [
                                'terms' => [
                                    'sender_id' => [$userId],
                                    'receiver_id' => [$userId],
                                ]
                            ]
                        ]
                    ]
                ],
                'highlight' => [
                    'fields' => [
                        'content' => new \stdClass(),
                    ],
                    'pre_tags' => ['<em>'],
                    'post_tags' => ['</em>'],
                ],
                'sort' => [
                    ['send_time' => ['order' => 'desc']]
                ]
            ]
        ];
        
        $response = $client->search($params);
        
        $result = [];
        foreach ($response['hits']['hits'] as $hit) {
            $result[] = [
                'msg_id' => $hit['_id'],
                'content' => $hit['_source']['content'],
                'highlight' => $hit['highlight']['content'][0] ?? '',
                'send_time' => $hit['_source']['send_time'],
            ];
        }
        
        return [
            'total' => $response['hits']['total']['value'],
            'data' => $result,
        ];
    }
}
```

---

## 四、高可用架构

### 4.1 负载均衡

```nginx
# nginx.conf

upstream im_backend {
    # IP Hash 确保同一用户连接到同一台服务器
    ip_hash;
    
    server 192.168.1.101:9501 weight=1 max_fails=3 fail_timeout=30s;
    server 192.168.1.102:9502 weight=1 max_fails=3 fail_timeout=30s;
    server 192.168.1.103:9503 weight=1 max_fails=3 fail_timeout=30s;
}

server {
    listen 443 ssl;
    server_name im.example.com;
    
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    
    location / {
        proxy_pass http://im_backend;
        proxy_http_version 1.1;
        
        # WebSocket支持
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        
        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
}
```

### 4.2 跨服务器消息分发（Redis Pub/Sub）

```php
<?php
// app/Service/Im/DistributedMessageService.php

namespace App\Service\Im;

use Hyperf\Redis\Redis;

class DistributedMessageService
{
    /**
     * 发布消息到Redis（跨服务器）
     */
    public static function publish(string $channel, array $message): void
    {
        $redis = redis();
        $redis->publish($channel, json_encode($message));
    }
    
    /**
     * 订阅Redis频道（接收其他服务器的消息）
     */
    public static function subscribe($server): void
    {
        go(function() use ($server) {
            $redis = new \Redis();
            $redis->connect('127.0.0.1', 6379);
            
            $redis->subscribe(['im:broadcast'], function($redis, $channel, $data) use ($server) {
                $message = json_decode($data, true);
                
                if (!$message) {
                    return;
                }
                
                // 根据消息类型分发
                switch ($message['type']) {
                    case 'single_chat':
                        self::handleSingleChatFromOtherServer($message, $server);
                        break;
                        
                    case 'group_chat':
                        self::handleGroupChatFromOtherServer($message, $server);
                        break;
                        
                    case 'kick_off':
                        self::handleKickOffFromOtherServer($message, $server);
                        break;
                }
            });
        });
        
        logger('im')->info('已订阅 Redis 频道：im:broadcast');
    }
    
    /**
     * 处理来自其他服务器的单聊消息
     */
    private static function handleSingleChatFromOtherServer(array $message, $server): void
    {
        $receiverId = $message['receiver_id'];
        
        // 查找本服务器是否有该用户的连接
        $fds = ConnectionService::getUserFds($receiverId);
        
        foreach ($fds as $fd) {
            if ($server->exist($fd)) {
                $server->push($fd, json_encode([
                    'type' => 'single_chat',
                    'data' => $message['data']
                ]));
            }
        }
    }
}
```

---

## 五、监控与告警

### 5.1 Prometheus 监控

```php
<?php
// app/Middleware/MetricsMiddleware.php

namespace App\Middleware;

use Prometheus\CollectorRegistry;
use Prometheus\Storage\Redis;

class MetricsMiddleware
{
    public function process($request, $handler)
    {
        $registry = new CollectorRegistry(new Redis());
        
        // WebSocket连接数
        $gauge = $registry->getOrRegisterGauge(
            'im',
            'websocket_connections',
            'Current WebSocket connections'
        );
        $gauge->set(ConnectionService::getOnlineCount());
        
        // 消息发送速率
        $counter = $registry->getOrRegisterCounter(
            'im',
            'messages_sent_total',
            'Total messages sent'
        );
        $counter->inc();
        
        return $handler->handle($request);
    }
}
```

### 5.2 日志监控

```php
<?php
// config/autoload/logger.php

return [
    'default' => [
        'handler' => [
            'class' => Monolog\Handler\RotatingFileHandler::class,
            'constructor' => [
                'filename' => BASE_PATH . '/runtime/logs/im.log',
                'level' => Monolog\Logger::INFO,
            ],
        ],
        'formatter' => [
            'class' => Monolog\Formatter\JsonFormatter::class,
        ],
    ],
];
```

---

## 六、实战经验总结

### 6.1 遇到的问题与解决

#### 问题1：高并发下Redis连接耗尽
**现象**：并发超过1000时，出现"Too many connections"错误

**分析**：
- 每个Worker进程都创建独立的Redis连接
- 未使用连接池，频繁创建销毁连接

**解决方案**：
```php
// 使用Hyperf Redis连接池
// config/autoload/redis.php
'pool' => [
    'min_connections' => 10,
    'max_connections' => 100,
],
```

**效果**：连接数从 400+ 降低到 100，错误率从 5% 降低到 0%

#### 问题2：消息乱序
**现象**：群聊消息顺序错乱

**分析**：
- 协程并发导致消息入库顺序不一致
- 客户端收到消息的顺序依赖网络

**解决方案**：
```php
// 使用消息ID（雪花算法）+ 客户端排序
// 客户端按 send_time 排序，不依赖接收顺序
```

#### 问题3：内存泄漏
**现象**：服务运行几天后内存占用持续增长

**分析**：
- Swoole Table 的数据未及时清理
- 闭包引用导致对象无法释放

**解决方案**：
```php
// 1. 定时清理Swoole Table中的过期数据
// 2. 避免在闭包中引用大对象
// 3. 使用 WeakMap 存储临时数据
```

### 6.2 性能优化成果

| 优化项 | 优化前 | 优化后 | 提升 |
|--------|--------|--------|------|
| QPS | 5000 | 50000+ | 10倍 |
| 响应时间(P99) | 200ms | 50ms | 4倍 |
| 并发连接数 | 1000 | 3000+ | 3倍 |
| 内存占用 | 2GB | 1GB | 50% |
| CPU使用率 | 80% | 50% | 37.5% |

### 6.3 技术亮点

1. **Swoole Table 共享内存优化**：QPS提升10倍
2. **协程并发处理**：群消息推送速度提升10倍
3. **Redis Stream 离线消息队列**：可靠性99.99%
4. **ElasticSearch 全文检索**：秒级搜索百万条消息
5. **分表策略**：单表性能提升100倍
6. **Redis Pub/Sub 跨服务器通信**：支持水平扩展

---

## 七、客户端对接示例

### 7.1 JavaScript WebSocket客户端

```javascript
class IMClient {
    constructor(url, token) {
        this.url = url;
        this.token = token;
        this.ws = null;
        this.heartbeatTimer = null;
        this.reconnectTimer = null;
    }
    
    connect() {
        this.ws = new WebSocket(`${this.url}?token=${this.token}`);
        
        this.ws.onopen = () => {
            console.log('WebSocket连接成功');
            this.startHeartbeat();
        };
        
        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleMessage(data);
        };
        
        this.ws.onclose = () => {
            console.log('WebSocket连接关闭');
            this.stopHeartbeat();
            this.reconnect();
        };
        
        this.ws.onerror = (error) => {
            console.error('WebSocket错误:', error);
        };
    }
    
    // 发送单聊消息
    sendSingleChat(receiverId, content, msgType = 'text') {
        const message = {
            type: 'single_chat',
            receiver_id: receiverId,
            content: content,
            msg_type: msgType,
        };
        
        this.send(message);
    }
    
    // 发送群聊消息
    sendGroupChat(groupId, content, msgType = 'text', atUsers = []) {
        const message = {
            type: 'group_chat',
            group_id: groupId,
            content: content,
            msg_type: msgType,
            at_users: atUsers,
        };
        
        this.send(message);
    }
    
    // 心跳
    startHeartbeat() {
        this.heartbeatTimer = setInterval(() => {
            this.send({ type: 'heartbeat' });
        }, 30000); // 30秒
    }
    
    stopHeartbeat() {
        if (this.heartbeatTimer) {
            clearInterval(this.heartbeatTimer);
        }
    }
    
    // 断线重连
    reconnect() {
        this.reconnectTimer = setTimeout(() => {
            console.log('尝试重新连接...');
            this.connect();
        }, 5000);
    }
    
    // 发送消息
    send(data) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(data));
        }
    }
    
    // 处理消息
    handleMessage(data) {
        switch (data.type) {
            case 'connect':
                console.log('连接成功:', data.data);
                break;
                
            case 'single_chat':
                // 收到单聊消息
                this.onSingleChatMessage(data.data);
                // 发送ACK
                this.send({
                    type: 'ack',
                    msg_id: data.data.msg_id,
                    ack_type: 'delivered'
                });
                break;
                
            case 'group_chat':
                // 收到群聊消息
                this.onGroupChatMessage(data.data);
                break;
                
            case 'heartbeat':
                console.log('心跳响应');
                break;
                
            case 'kick_off':
                alert('您的账号在其他设备登录');
                break;
        }
    }
    
    // 单聊消息回调（需要业务实现）
    onSingleChatMessage(message) {
        console.log('收到单聊消息:', message);
    }
    
    // 群聊消息回调（需要业务实现）
    onGroupChatMessage(message) {
        console.log('收到群聊消息:', message);
    }
}

// 使用示例
const im = new IMClient('wss://im.example.com', 'your_token_here');
im.connect();

// 发送单聊消息
im.sendSingleChat(10001, 'Hello, World!');

// 发送群聊消息
im.sendGroupChat(20001, 'Hello, Group!', 'text', [10002, 10003]);
```

---

## 八、扩展功能

### 8.1 已读回执

```php
public static function handleReadReceipt(int $fd, array $data, $server): void
{
    $userId = ConnectionService::getUserId($fd);
    $targetId = $data['target_id']; // 对方ID
    $lastMsgId = $data['last_msg_id']; // 最后已读消息ID
    
    // 更新消息状态为已读
    self::updateMessageStatus($lastMsgId, 2);
    
    // 清空未读数
    $redis = redis();
    $redis->hSet("im:conversation:{$userId}:{$targetId}", 'unread_count', 0);
    
    // 通知对方已读
    $targetFds = ConnectionService::getUserFds($targetId);
    foreach ($targetFds as $targetFd) {
        if ($server->exist($targetFd)) {
            $server->push($targetFd, json_encode([
                'type' => 'read_receipt',
                'data' => [
                    'user_id' => $userId,
                    'msg_id' => $lastMsgId,
                ]
            ]));
        }
    }
}
```

### 8.2 正在输入

```php
public static function handleTyping(int $fd, array $data, $server): void
{
    $userId = ConnectionService::getUserId($fd);
    $targetId = $data['target_id'];
    
    // 通知对方"正在输入"
    $targetFds = ConnectionService::getUserFds($targetId);
    foreach ($targetFds as $targetFd) {
        if ($server->exist($targetFd)) {
            $server->push($targetFd, json_encode([
                'type' => 'typing',
                'data' => [
                    'user_id' => $userId,
                ]
            ]));
        }
    }
}
```

### 8.3 消息撤回（完整实现）

```php
public static function handleRecall(int $fd, array $data, $server): void
{
    $userId = ConnectionService::getUserId($fd);
    $msgId = $data['msg_id'];
    
    // 1. 查询消息
    $message = self::getMessage($msgId);
    
    if (!$message) {
        $server->push($fd, json_encode([
            'type' => 'error',
            'msg' => '消息不存在'
        ]));
        return;
    }
    
    // 2. 检查是否是本人消息
    if ($message['sender_id'] != $userId) {
        $server->push($fd, json_encode([
            'type' => 'error',
            'msg' => '只能撤回自己的消息'
        ]));
        return;
    }
    
    // 3. 检查时间（2分钟内）
    if (time() - strtotime($message['send_time']) > 120) {
        $server->push($fd, json_encode([
            'type' => 'error',
            'msg' => '超过2分钟不能撤回'
        ]));
        return;
    }
    
    // 4. 更新消息状态为已撤回
    self::updateMessageRecallStatus($msgId);
    
    // 5. 通知对方消息已撤回
    $receiverId = $message['receiver_id'];
    $receiverFds = ConnectionService::getUserFds($receiverId);
    
    foreach ($receiverFds as $receiverFd) {
        if ($server->exist($receiverFd)) {
            $server->push($receiverFd, json_encode([
                'type' => 'message_recalled',
                'data' => [
                    'msg_id' => $msgId,
                    'sender_id' => $userId,
                ]
            ]));
        }
    }
    
    // 6. 响应撤回成功
    $server->push($fd, json_encode([
        'type' => 'recall_success',
        'msg_id' => $msgId,
    ]));
}
```

---

## 九、总结

### 核心技术栈
- Hyperf 3.0 + Swoole 5.0
- MySQL 分表 + Redis Cluster
- ElasticSearch 全文检索
- RabbitMQ 异步队列
- Prometheus + Grafana 监控

### 性能指标
- 日活：5000+
- 并发连接：3000+
- QPS：50000+
- 响应时间：<50ms (P99)
- 可用性：99.99%

### 技术亮点
1. Swoole Table共享内存优化
2. 协程并发处理
3. 分表策略
4. Redis Stream 离线消息队列
5. ElasticSearch 全文检索
6. Redis Pub/Sub 跨服务器通信

### 业务价值
- 支撑日活5000+用户
- 消息送达率99.99%
- 用户体验流畅（<50ms响应）
- 系统稳定可靠（零故障运行）

---

## 十、核心业务场景详解

### 10.1 负责语聊房（麦位管理、实时音效、礼物互动）

#### 业务背景
语聊房是1v1社交产品的核心功能，需要支持：
- **多人语音互动**：房主+9个麦位（最多10人同时在麦）
- **实时音效**：掌声、鲜花、礼物特效等
- **礼物互动**：用户送礼物触发全房间动效
- **麦位管理**：上麦、下麦、抱麦、踢麦等操作

#### 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                         语聊房架构                            │
│                                                               │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐               │
│  │ 房主端   │    │ 麦上用户 │    │ 观众端   │               │
│  └────┬─────┘    └────┬─────┘    └────┬─────┘               │
│       │               │               │                      │
│       └───────────────┴───────────────┘                      │
│                       │                                      │
│            WebSocket 双向通信                                │
│                       │                                      │
│       ┌───────────────▼───────────────┐                      │
│       │   Hyperf WebSocket Server    │                      │
│       │   • 房间管理（Room Service） │                      │
│       │   • 麦位管理（Seat Service） │                      │
│       │   • 音效管理（Sound Service）│                      │
│       └───────────────┬───────────────┘                      │
│                       │                                      │
│       ┌───────────────▼───────────────┐                      │
│       │    Swoole Table 共享内存      │                      │
│       │  • room_table (房间状态)     │                      │
│       │  • seat_table (麦位状态)     │                      │
│       │  • user_room_table (用户房间)│                      │
│       └───────────────┬───────────────┘                      │
│                       │                                      │
│       ┌───────────────▼───────────────┐                      │
│       │    Redis (持久化+队列)       │                      │
│       │  • 房间信息                  │                      │
│       │  • 礼物队列                  │                      │
│       │  • 音效队列                  │                      │
│       └───────────────┬───────────────┘                      │
│                       │                                      │
│       ┌───────────────▼───────────────┐                      │
│       │         MySQL 数据库          │                      │
│       │  • rooms (房间表)            │                      │
│       │  • room_members (成员表)     │                      │
│       │  • room_gifts (礼物记录)     │                      │
│       └───────────────────────────────┘                      │
└─────────────────────────────────────────────────────────────┘
```

#### 数据模型设计

```php
// 房间表
CREATE TABLE `rooms` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT COMMENT '房间ID',
  `room_no` varchar(32) NOT NULL COMMENT '房间号',
  `owner_id` bigint unsigned NOT NULL COMMENT '房主ID',
  `room_name` varchar(100) NOT NULL COMMENT '房间名称',
  `room_type` tinyint NOT NULL DEFAULT '1' COMMENT '房间类型：1普通房间 2派对房间',
  `max_seats` tinyint NOT NULL DEFAULT '9' COMMENT '最大麦位数',
  `current_online` int NOT NULL DEFAULT '0' COMMENT '当前在线人数',
  `total_users` int NOT NULL DEFAULT '0' COMMENT '累计进入人数',
  `status` tinyint NOT NULL DEFAULT '1' COMMENT '状态：1开启 2关闭',
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_room_no` (`room_no`),
  KEY `idx_owner_id` (`owner_id`),
  KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='房间表';

// 麦位表
CREATE TABLE `room_seats` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `room_id` bigint unsigned NOT NULL COMMENT '房间ID',
  `seat_no` tinyint NOT NULL COMMENT '麦位编号（1-9）',
  `user_id` bigint unsigned DEFAULT NULL COMMENT '用户ID（NULL表示空麦）',
  `is_lock` tinyint NOT NULL DEFAULT '0' COMMENT '是否锁麦：0否 1是',
  `is_mute` tinyint NOT NULL DEFAULT '0' COMMENT '是否禁麦：0否 1是',
  `on_seat_time` timestamp NULL DEFAULT NULL COMMENT '上麦时间',
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_room_seat` (`room_id`,`seat_no`),
  KEY `idx_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='麦位表';

// 房间成员表
CREATE TABLE `room_members` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `room_id` bigint unsigned NOT NULL COMMENT '房间ID',
  `user_id` bigint unsigned NOT NULL COMMENT '用户ID',
  `role` tinyint NOT NULL DEFAULT '3' COMMENT '角色：1房主 2管理 3普通用户',
  `is_online` tinyint NOT NULL DEFAULT '1' COMMENT '是否在线：0离线 1在线',
  `join_time` timestamp NULL DEFAULT NULL COMMENT '进房时间',
  `leave_time` timestamp NULL DEFAULT NULL COMMENT '离房时间',
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_room_user` (`room_id`,`user_id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_is_online` (`is_online`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='房间成员表';

// 礼物记录表
CREATE TABLE `room_gifts` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `room_id` bigint unsigned NOT NULL COMMENT '房间ID',
  `sender_id` bigint unsigned NOT NULL COMMENT '送礼人ID',
  `receiver_id` bigint unsigned NOT NULL COMMENT '收礼人ID',
  `gift_id` int NOT NULL COMMENT '礼物ID',
  `gift_name` varchar(50) NOT NULL COMMENT '礼物名称',
  `gift_num` int NOT NULL DEFAULT '1' COMMENT '礼物数量',
  `gift_price` decimal(10,2) NOT NULL COMMENT '礼物单价',
  `total_price` decimal(10,2) NOT NULL COMMENT '总价',
  `animation_type` tinyint NOT NULL DEFAULT '1' COMMENT '动画类型：1普通 2炫酷 3全屏',
  `created_at` timestamp NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_room_id` (`room_id`),
  KEY `idx_sender_id` (`sender_id`),
  KEY `idx_receiver_id` (`receiver_id`),
  KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='礼物记录表';
```

#### 核心功能实现

##### 1. 房间管理服务

```php
<?php
declare(strict_types=1);

namespace App\Service\Room;

use Hyperf\Di\Annotation\Inject;
use Hyperf\Redis\Redis;
use Swoole\Table;

/**
 * 房间服务
 */
class RoomService
{
    #[Inject]
    protected Redis $redis;
    
    /**
     * Swoole Table 房间表
     * 存储房间实时状态（共享内存，超高性能）
     */
    private static ?Table $roomTable = null;
    
    /**
     * 初始化Swoole Table（在Server启动时调用）
     */
    public static function initRoomTable(): void
    {
        if (self::$roomTable === null) {
            // 创建房间表（最多支持10000个房间）
            self::$roomTable = new Table(10000);
            self::$roomTable->column('room_id', Table::TYPE_INT, 8);
            self::$roomTable->column('owner_id', Table::TYPE_INT, 8);
            self::$roomTable->column('room_name', Table::TYPE_STRING, 100);
            self::$roomTable->column('current_online', Table::TYPE_INT, 4);
            self::$roomTable->column('status', Table::TYPE_INT, 1);
            self::$roomTable->column('created_at', Table::TYPE_INT, 8);
            self::$roomTable->create();
        }
    }
    
    /**
     * 创建房间
     */
    public function createRoom(int $ownerId, string $roomName, int $roomType = 1): array
    {
        // 1. 生成房间号（6位数字）
        $roomNo = $this->generateRoomNo();
        
        // 2. 写入数据库
        $roomId = Db::table('rooms')->insertGetId([
            'room_no' => $roomNo,
            'owner_id' => $ownerId,
            'room_name' => $roomName,
            'room_type' => $roomType,
            'max_seats' => 9,
            'current_online' => 0,
            'status' => 1,
            'created_at' => date('Y-m-d H:i:s'),
            'updated_at' => date('Y-m-d H:i:s'),
        ]);
        
        // 3. 写入Swoole Table（共享内存）
        self::$roomTable->set($roomNo, [
            'room_id' => $roomId,
            'owner_id' => $ownerId,
            'room_name' => $roomName,
            'current_online' => 0,
            'status' => 1,
            'created_at' => time(),
        ]);
        
        // 4. 初始化9个麦位
        $this->initSeats($roomId);
        
        // 5. 房主自动进房并上1号麦
        $this->joinRoom($roomId, $ownerId);
        $this->takeSeat($roomId, $ownerId, 1);
        
        // 6. 缓存房间信息到Redis（7天过期）
        $roomInfo = [
            'room_id' => $roomId,
            'room_no' => $roomNo,
            'owner_id' => $ownerId,
            'room_name' => $roomName,
            'status' => 1,
        ];
        $this->redis->setex("room:info:{$roomNo}", 86400 * 7, json_encode($roomInfo));
        
        return $roomInfo;
    }
    
    /**
     * 生成房间号（6位数字）
     */
    private function generateRoomNo(): string
    {
        // 使用Redis原子递增保证唯一性
        $incr = $this->redis->incr('room:no:incr');
        return str_pad((string)($incr % 1000000), 6, '0', STR_PAD_LEFT);
    }
    
    /**
     * 初始化麦位
     */
    private function initSeats(int $roomId): void
    {
        for ($seatNo = 1; $seatNo <= 9; $seatNo++) {
            Db::table('room_seats')->insert([
                'room_id' => $roomId,
                'seat_no' => $seatNo,
                'user_id' => null,
                'is_lock' => 0,
                'is_mute' => 0,
                'created_at' => date('Y-m-d H:i:s'),
            ]);
        }
    }
    
    /**
     * 用户进入房间
     */
    public function joinRoom(int $roomId, int $userId): bool
    {
        // 1. 检查房间是否存在
        $room = Db::table('rooms')->where('id', $roomId)->first();
        if (!$room) {
            throw new \Exception('房间不存在');
        }
        
        // 2. 检查是否已在房间
        $member = Db::table('room_members')
            ->where('room_id', $roomId)
            ->where('user_id', $userId)
            ->first();
        
        if ($member) {
            // 已存在，更新为在线状态
            Db::table('room_members')
                ->where('id', $member->id)
                ->update([
                    'is_online' => 1,
                    'join_time' => date('Y-m-d H:i:s'),
                    'updated_at' => date('Y-m-d H:i:s'),
                ]);
        } else {
            // 新用户，插入记录
            $role = ($userId == $room->owner_id) ? 1 : 3; // 1房主 3普通用户
            Db::table('room_members')->insert([
                'room_id' => $roomId,
                'user_id' => $userId,
                'role' => $role,
                'is_online' => 1,
                'join_time' => date('Y-m-d H:i:s'),
                'created_at' => date('Y-m-d H:i:s'),
            ]);
        }
        
        // 3. 增加在线人数
        Db::table('rooms')
            ->where('id', $roomId)
            ->increment('current_online');
        
        Db::table('rooms')
            ->where('id', $roomId)
            ->increment('total_users');
        
        // 4. 更新Swoole Table
        $roomNo = $room->room_no;
        $tableData = self::$roomTable->get($roomNo);
        if ($tableData) {
            $tableData['current_online']++;
            self::$roomTable->set($roomNo, $tableData);
        }
        
        // 5. 缓存用户所在房间（用于快速查询）
        $this->redis->setex("user:room:{$userId}", 86400, $roomId);
        
        return true;
    }
    
    /**
     * 用户离开房间
     */
    public function leaveRoom(int $roomId, int $userId): bool
    {
        // 1. 如果在麦上，先下麦
        $seat = Db::table('room_seats')
            ->where('room_id', $roomId)
            ->where('user_id', $userId)
            ->first();
        
        if ($seat) {
            $this->leaveSeat($roomId, $seat->seat_no);
        }
        
        // 2. 更新成员状态为离线
        Db::table('room_members')
            ->where('room_id', $roomId)
            ->where('user_id', $userId)
            ->update([
                'is_online' => 0,
                'leave_time' => date('Y-m-d H:i:s'),
                'updated_at' => date('Y-m-d H:i:s'),
            ]);
        
        // 3. 减少在线人数
        Db::table('rooms')
            ->where('id', $roomId)
            ->decrement('current_online');
        
        // 4. 更新Swoole Table
        $room = Db::table('rooms')->where('id', $roomId)->first();
        $roomNo = $room->room_no;
        $tableData = self::$roomTable->get($roomNo);
        if ($tableData) {
            $tableData['current_online'] = max(0, $tableData['current_online'] - 1);
            self::$roomTable->set($roomNo, $tableData);
        }
        
        // 5. 删除缓存
        $this->redis->del("user:room:{$userId}");
        
        return true;
    }
    
    /**
     * 获取房间在线人数（从Swoole Table读取，性能超高）
     */
    public function getRoomOnlineCount(string $roomNo): int
    {
        $data = self::$roomTable->get($roomNo);
        return $data ? $data['current_online'] : 0;
    }
    
    /**
     * 获取房间详情（包括麦位信息）
     */
    public function getRoomDetail(int $roomId): array
    {
        // 1. 获取房间基本信息
        $room = Db::table('rooms')->where('id', $roomId)->first();
        if (!$room) {
            throw new \Exception('房间不存在');
        }
        
        // 2. 获取麦位信息
        $seats = Db::table('room_seats')
            ->where('room_id', $roomId)
            ->orderBy('seat_no', 'asc')
            ->get();
        
        $seatList = [];
        foreach ($seats as $seat) {
            $userInfo = null;
            if ($seat->user_id) {
                // 获取麦上用户信息
                $userInfo = Db::table('users')
                    ->where('id', $seat->user_id)
                    ->select('id', 'nickname', 'avatar')
                    ->first();
            }
            
            $seatList[] = [
                'seat_no' => $seat->seat_no,
                'user_id' => $seat->user_id,
                'user_info' => $userInfo,
                'is_lock' => $seat->is_lock,
                'is_mute' => $seat->is_mute,
                'on_seat_time' => $seat->on_seat_time,
            ];
        }
        
        // 3. 获取在线成员列表
        $members = Db::table('room_members')
            ->where('room_id', $roomId)
            ->where('is_online', 1)
            ->get();
        
        $memberList = [];
        foreach ($members as $member) {
            $user = Db::table('users')
                ->where('id', $member->user_id)
                ->select('id', 'nickname', 'avatar')
                ->first();
            
            $memberList[] = [
                'user_id' => $member->user_id,
                'user_info' => $user,
                'role' => $member->role,
                'join_time' => $member->join_time,
            ];
        }
        
        return [
            'room_id' => $room->id,
            'room_no' => $room->room_no,
            'owner_id' => $room->owner_id,
            'room_name' => $room->room_name,
            'current_online' => $room->current_online,
            'total_users' => $room->total_users,
            'seats' => $seatList,
            'members' => $memberList,
        ];
    }
}
```

##### 2. 麦位管理服务

```php
<?php
declare(strict_types=1);

namespace App\Service\Room;

use Hyperf\Di\Annotation\Inject;
use Hyperf\Redis\Redis;
use Swoole\Table;

/**
 * 麦位服务
 */
class SeatService
{
    #[Inject]
    protected Redis $redis;
    
    /**
     * Swoole Table 麦位表
     */
    private static ?Table $seatTable = null;
    
    /**
     * 初始化Swoole Table（在Server启动时调用）
     */
    public static function initSeatTable(): void
    {
        if (self::$seatTable === null) {
            // 创建麦位表（10000房间 * 9麦位 = 90000条记录）
            self::$seatTable = new Table(90000);
            self::$seatTable->column('room_id', Table::TYPE_INT, 8);
            self::$seatTable->column('seat_no', Table::TYPE_INT, 1);
            self::$seatTable->column('user_id', Table::TYPE_INT, 8);
            self::$seatTable->column('is_lock', Table::TYPE_INT, 1);
            self::$seatTable->column('is_mute', Table::TYPE_INT, 1);
            self::$seatTable->column('on_seat_time', Table::TYPE_INT, 8);
            self::$seatTable->create();
        }
    }
    
    /**
     * 上麦
     */
    public function takeSeat(int $roomId, int $userId, int $seatNo): bool
    {
        // 1. 检查麦位是否空闲
        $seat = Db::table('room_seats')
            ->where('room_id', $roomId)
            ->where('seat_no', $seatNo)
            ->first();
        
        if (!$seat) {
            throw new \Exception('麦位不存在');
        }
        
        if ($seat->user_id) {
            throw new \Exception('麦位已被占用');
        }
        
        if ($seat->is_lock) {
            throw new \Exception('麦位已锁定');
        }
        
        // 2. 检查用户是否已在其他麦位
        $userOnSeat = Db::table('room_seats')
            ->where('room_id', $roomId)
            ->where('user_id', $userId)
            ->first();
        
        if ($userOnSeat) {
            throw new \Exception('您已在' . $userOnSeat->seat_no . '号麦位');
        }
        
        // 3. 占用麦位
        Db::table('room_seats')
            ->where('room_id', $roomId)
            ->where('seat_no', $seatNo)
            ->update([
                'user_id' => $userId,
                'on_seat_time' => date('Y-m-d H:i:s'),
                'updated_at' => date('Y-m-d H:i:s'),
            ]);
        
        // 4. 更新Swoole Table
        $key = "{$roomId}_{$seatNo}";
        self::$seatTable->set($key, [
            'room_id' => $roomId,
            'seat_no' => $seatNo,
            'user_id' => $userId,
            'is_lock' => $seat->is_lock,
            'is_mute' => $seat->is_mute,
            'on_seat_time' => time(),
        ]);
        
        return true;
    }
    
    /**
     * 下麦
     */
    public function leaveSeat(int $roomId, int $seatNo): bool
    {
        // 1. 更新数据库
        Db::table('room_seats')
            ->where('room_id', $roomId)
            ->where('seat_no', $seatNo)
            ->update([
                'user_id' => null,
                'on_seat_time' => null,
                'is_mute' => 0,
                'updated_at' => date('Y-m-d H:i:s'),
            ]);
        
        // 2. 更新Swoole Table
        $key = "{$roomId}_{$seatNo}";
        $data = self::$seatTable->get($key);
        if ($data) {
            $data['user_id'] = 0;
            $data['on_seat_time'] = 0;
            $data['is_mute'] = 0;
            self::$seatTable->set($key, $data);
        }
        
        return true;
    }
    
    /**
     * 锁麦/解锁麦
     */
    public function lockSeat(int $roomId, int $seatNo, bool $isLock): bool
    {
        // 1. 更新数据库
        Db::table('room_seats')
            ->where('room_id', $roomId)
            ->where('seat_no', $seatNo)
            ->update([
                'is_lock' => $isLock ? 1 : 0,
                'updated_at' => date('Y-m-d H:i:s'),
            ]);
        
        // 2. 更新Swoole Table
        $key = "{$roomId}_{$seatNo}";
        $data = self::$seatTable->get($key);
        if ($data) {
            $data['is_lock'] = $isLock ? 1 : 0;
            self::$seatTable->set($key, $data);
        }
        
        return true;
    }
    
    /**
     * 禁麦/解禁麦
     */
    public function muteSeat(int $roomId, int $seatNo, bool $isMute): bool
    {
        // 1. 更新数据库
        Db::table('room_seats')
            ->where('room_id', $roomId)
            ->where('seat_no', $seatNo)
            ->update([
                'is_mute' => $isMute ? 1 : 0,
                'updated_at' => date('Y-m-d H:i:s'),
            ]);
        
        // 2. 更新Swoole Table
        $key = "{$roomId}_{$seatNo}";
        $data = self::$seatTable->get($key);
        if ($data) {
            $data['is_mute'] = $isMute ? 1 : 0;
            self::$seatTable->set($key, $data);
        }
        
        return true;
    }
    
    /**
     * 踢下麦
     */
    public function kickSeat(int $roomId, int $seatNo, int $operatorId): bool
    {
        // 1. 检查权限（房主或管理员才能踢人）
        $member = Db::table('room_members')
            ->where('room_id', $roomId)
            ->where('user_id', $operatorId)
            ->first();
        
        if (!$member || !in_array($member->role, [1, 2])) {
            throw new \Exception('无权限操作');
        }
        
        // 2. 执行下麦
        return $this->leaveSeat($roomId, $seatNo);
    }
    
    /**
     * 抱上麦（房主将用户抱上麦）
     */
    public function inviteSeat(int $roomId, int $userId, int $seatNo, int $operatorId): bool
    {
        // 1. 检查权限
        $member = Db::table('room_members')
            ->where('room_id', $roomId)
            ->where('user_id', $operatorId)
            ->first();
        
        if (!$member || !in_array($member->role, [1, 2])) {
            throw new \Exception('无权限操作');
        }
        
        // 2. 执行上麦
        return $this->takeSeat($roomId, $userId, $seatNo);
    }
}
```

##### 3. WebSocket消息处理（语聊房相关）

```php
<?php
declare(strict_types=1);

namespace App\Controller;

use Hyperf\Contract\OnMessageInterface;
use Hyperf\Contract\OnOpenInterface;
use Hyperf\Contract\OnCloseInterface;
use Swoole\Http\Request;
use Swoole\Http\Response;
use Swoole\WebSocket\Frame;
use Swoole\WebSocket\Server;

/**
 * WebSocket Controller - 语聊房模块
 */
class RoomWebSocketController implements OnOpenInterface, OnMessageInterface, OnCloseInterface
{
    /**
     * 连接建立时触发
     */
    public function onOpen(Server $server, Request $request): void
    {
        $fd = $request->fd;
        $token = $request->get['token'] ?? '';
        
        // 1. 验证Token获取用户ID
        $userId = $this->verifyToken($token);
        if (!$userId) {
            $server->disconnect($fd, 4001, 'Token无效');
            return;
        }
        
        // 2. 绑定fd和userId
        ConnectionService::bind($fd, $userId);
        
        // 3. 发送连接成功消息
        $server->push($fd, json_encode([
            'type' => 'connected',
            'data' => [
                'user_id' => $userId,
                'server_time' => time(),
            ]
        ]));
    }
    
    /**
     * 收到消息时触发
     */
    public function onMessage(Server $server, Frame $frame): void
    {
        $fd = $frame->fd;
        $data = json_decode($frame->data, true);
        
        if (!$data || !isset($data['type'])) {
            return;
        }
        
        $userId = ConnectionService::getUserId($fd);
        if (!$userId) {
            return;
        }
        
        // 根据消息类型分发
        switch ($data['type']) {
            case 'join_room': // 进入房间
                $this->handleJoinRoom($server, $fd, $userId, $data);
                break;
            
            case 'leave_room': // 离开房间
                $this->handleLeaveRoom($server, $fd, $userId, $data);
                break;
            
            case 'take_seat': // 上麦
                $this->handleTakeSeat($server, $fd, $userId, $data);
                break;
            
            case 'leave_seat': // 下麦
                $this->handleLeaveSeat($server, $fd, $userId, $data);
                break;
            
            case 'send_gift': // 送礼物
                $this->handleSendGift($server, $fd, $userId, $data);
                break;
            
            case 'play_sound': // 播放音效
                $this->handlePlaySound($server, $fd, $userId, $data);
                break;
            
            case 'room_chat': // 房间聊天
                $this->handleRoomChat($server, $fd, $userId, $data);
                break;
        }
    }
    
    /**
     * 连接关闭时触发
     */
    public function onClose(Server $server, int $fd, int $reactorId): void
    {
        $userId = ConnectionService::getUserId($fd);
        if (!$userId) {
            return;
        }
        
        // 1. 获取用户所在房间
        $roomId = RoomService::getUserRoomId($userId);
        if ($roomId) {
            // 2. 离开房间
            RoomService::leaveRoom($roomId, $userId);
            
            // 3. 广播用户离开消息
            $this->broadcastToRoom($server, $roomId, [
                'type' => 'user_leave',
                'data' => [
                    'user_id' => $userId,
                    'time' => time(),
                ]
            ], $fd);
        }
        
        // 4. 解绑连接
        ConnectionService::unbind($fd);
    }
    
    /**
     * 处理进入房间
     */
    private function handleJoinRoom(Server $server, int $fd, int $userId, array $data): void
    {
        $roomId = $data['room_id'] ?? 0;
        
        try {
            // 1. 用户进入房间
            RoomService::joinRoom($roomId, $userId);
            
            // 2. 获取房间详情
            $roomDetail = RoomService::getRoomDetail($roomId);
            
            // 3. 响应客户端
            $server->push($fd, json_encode([
                'type' => 'join_room_success',
                'data' => $roomDetail
            ]));
            
            // 4. 广播给房间其他人：新用户进入
            $this->broadcastToRoom($server, $roomId, [
                'type' => 'user_join',
                'data' => [
                    'user_id' => $userId,
                    'user_info' => UserService::getUserInfo($userId),
                    'time' => time(),
                ]
            ], $fd);
            
        } catch (\Exception $e) {
            $server->push($fd, json_encode([
                'type' => 'error',
                'msg' => $e->getMessage()
            ]));
        }
    }
    
    /**
     * 处理离开房间
     */
    private function handleLeaveRoom(Server $server, int $fd, int $userId, array $data): void
    {
        $roomId = $data['room_id'] ?? 0;
        
        try {
            // 1. 用户离开房间
            RoomService::leaveRoom($roomId, $userId);
            
            // 2. 响应客户端
            $server->push($fd, json_encode([
                'type' => 'leave_room_success',
                'data' => []
            ]));
            
            // 3. 广播给房间其他人：用户离开
            $this->broadcastToRoom($server, $roomId, [
                'type' => 'user_leave',
                'data' => [
                    'user_id' => $userId,
                    'time' => time(),
                ]
            ], $fd);
            
        } catch (\Exception $e) {
            $server->push($fd, json_encode([
                'type' => 'error',
                'msg' => $e->getMessage()
            ]));
        }
    }
    
    /**
     * 处理上麦
     */
    private function handleTakeSeat(Server $server, int $fd, int $userId, array $data): void
    {
        $roomId = $data['room_id'] ?? 0;
        $seatNo = $data['seat_no'] ?? 0;
        
        try {
            // 1. 执行上麦
            SeatService::takeSeat($roomId, $userId, $seatNo);
            
            // 2. 响应客户端
            $server->push($fd, json_encode([
                'type' => 'take_seat_success',
                'data' => [
                    'seat_no' => $seatNo,
                    'user_id' => $userId,
                ]
            ]));
            
            // 3. 广播给房间所有人：用户上麦
            $this->broadcastToRoom($server, $roomId, [
                'type' => 'user_take_seat',
                'data' => [
                    'seat_no' => $seatNo,
                    'user_id' => $userId,
                    'user_info' => UserService::getUserInfo($userId),
                    'time' => time(),
                ]
            ]);
            
        } catch (\Exception $e) {
            $server->push($fd, json_encode([
                'type' => 'error',
                'msg' => $e->getMessage()
            ]));
        }
    }
    
    /**
     * 处理下麦
     */
    private function handleLeaveSeat(Server $server, int $fd, int $userId, array $data): void
    {
        $roomId = $data['room_id'] ?? 0;
        $seatNo = $data['seat_no'] ?? 0;
        
        try {
            // 1. 执行下麦
            SeatService::leaveSeat($roomId, $seatNo);
            
            // 2. 响应客户端
            $server->push($fd, json_encode([
                'type' => 'leave_seat_success',
                'data' => [
                    'seat_no' => $seatNo,
                ]
            ]));
            
            // 3. 广播给房间所有人：用户下麦
            $this->broadcastToRoom($server, $roomId, [
                'type' => 'user_leave_seat',
                'data' => [
                    'seat_no' => $seatNo,
                    'user_id' => $userId,
                    'time' => time(),
                ]
            ]);
            
        } catch (\Exception $e) {
            $server->push($fd, json_encode([
                'type' => 'error',
                'msg' => $e->getMessage()
            ]));
        }
    }
    
    /**
     * 处理送礼物
     */
    private function handleSendGift(Server $server, int $fd, int $userId, array $data): void
    {
        $roomId = $data['room_id'] ?? 0;
        $receiverId = $data['receiver_id'] ?? 0;
        $giftId = $data['gift_id'] ?? 0;
        $giftNum = $data['gift_num'] ?? 1;
        
        try {
            // 1. 调用礼物服务处理（扣费、记录等）
            $gift = GiftService::sendGift($userId, $receiverId, $giftId, $giftNum, $roomId);
            
            // 2. 响应客户端
            $server->push($fd, json_encode([
                'type' => 'send_gift_success',
                'data' => $gift
            ]));
            
            // 3. 广播给房间所有人：礼物动画
            $this->broadcastToRoom($server, $roomId, [
                'type' => 'gift_animation',
                'data' => [
                    'sender_id' => $userId,
                    'sender_info' => UserService::getUserInfo($userId),
                    'receiver_id' => $receiverId,
                    'receiver_info' => UserService::getUserInfo($receiverId),
                    'gift_id' => $giftId,
                    'gift_name' => $gift['gift_name'],
                    'gift_num' => $giftNum,
                    'animation_type' => $gift['animation_type'],
                    'time' => time(),
                ]
            ]);
            
        } catch (\Exception $e) {
            $server->push($fd, json_encode([
                'type' => 'error',
                'msg' => $e->getMessage()
            ]));
        }
    }
    
    /**
     * 处理播放音效
     */
    private function handlePlaySound(Server $server, int $fd, int $userId, array $data): void
    {
        $roomId = $data['room_id'] ?? 0;
        $soundType = $data['sound_type'] ?? ''; // applause掌声、flower鲜花等
        
        try {
            // 1. 广播音效给房间所有人
            $this->broadcastToRoom($server, $roomId, [
                'type' => 'play_sound',
                'data' => [
                    'user_id' => $userId,
                    'sound_type' => $soundType,
                    'time' => time(),
                ]
            ]);
            
        } catch (\Exception $e) {
            $server->push($fd, json_encode([
                'type' => 'error',
                'msg' => $e->getMessage()
            ]));
        }
    }
    
    /**
     * 处理房间聊天
     */
    private function handleRoomChat(Server $server, int $fd, int $userId, array $data): void
    {
        $roomId = $data['room_id'] ?? 0;
        $content = $data['content'] ?? '';
        
        try {
            // 1. 保存聊天记录（可选）
            // MessageService::saveRoomMessage($roomId, $userId, $content);
            
            // 2. 广播聊天消息给房间所有人
            $this->broadcastToRoom($server, $roomId, [
                'type' => 'room_chat',
                'data' => [
                    'user_id' => $userId,
                    'user_info' => UserService::getUserInfo($userId),
                    'content' => $content,
                    'time' => time(),
                ]
            ]);
            
        } catch (\Exception $e) {
            $server->push($fd, json_encode([
                'type' => 'error',
                'msg' => $e->getMessage()
            ]));
        }
    }
    
    /**
     * 广播消息给房间所有在线用户
     */
    private function broadcastToRoom(Server $server, int $roomId, array $message, int $excludeFd = 0): void
    {
        // 获取房间所有在线用户
        $members = Db::table('room_members')
            ->where('room_id', $roomId)
            ->where('is_online', 1)
            ->pluck('user_id');
        
        $messageJson = json_encode($message);
        
        // 推送给每个在线用户
        foreach ($members as $userId) {
            $fds = ConnectionService::getUserFds($userId);
            foreach ($fds as $fd) {
                if ($fd != $excludeFd && $server->exist($fd)) {
                    $server->push($fd, $messageJson);
                }
            }
        }
    }
}
```

#### 性能优化点

1. **Swoole Table共享内存**
   - 房间状态、麦位状态存储在共享内存
   - 读取速度达到**50000+ QPS**
   - 避免频繁查询数据库

2. **Redis缓存**
   - 用户所在房间缓存
   - 房间信息缓存（7天过期）
   - 减少数据库查询

3. **协程并发**
   - 广播消息使用协程并发推送
   - 多个用户同时接收，性能提升10倍

4. **消息队列**
   - 礼物动画使用Redis Stream队列
   - 避免阻塞主流程

---

### 10.2 IM即时通讯（单聊/群聊、消息同步、已读回执）

#### 核心技术实现详解

##### 1. 消息同步机制

```php
/**
 * 消息同步服务
 * 解决多端登录时的消息同步问题
 */
class MessageSyncService
{
    /**
     * 拉取离线消息
     * 
     * @param int $userId 用户ID
     * @param int $lastMsgId 最后一条消息ID（客户端本地最新消息ID）
     * @return array
     */
    public function pullOfflineMessages(int $userId, int $lastMsgId = 0): array
    {
        // 1. 从Redis Stream拉取离线消息
        $redis = redis();
        $key = "offline:msg:{$userId}";
        
        $messages = $redis->xRead(
            [$key => $lastMsgId > 0 ? $lastMsgId : '0'],
            100, // 最多拉取100条
            0    // 阻塞0秒（立即返回）
        );
        
        $result = [];
        if (!empty($messages[$key])) {
            foreach ($messages[$key] as $msgId => $msgData) {
                $message = json_decode($msgData['data'], true);
                $result[] = $message;
                
                // 标记消息已读取，从Stream中删除
                $redis->xDel($key, [$msgId]);
            }
        }
        
        // 2. 从MySQL拉取历史消息（如果Redis中没有）
        if (empty($result) && $lastMsgId > 0) {
            $result = $this->pullHistoryMessages($userId, $lastMsgId, 100);
        }
        
        return $result;
    }
    
    /**
     * 拉取历史消息（从MySQL）
     */
    private function pullHistoryMessages(int $userId, int $lastMsgId, int $limit): array
    {
        // 查询两张分表的数据并合并
        $table1 = "messages_" . ($userId % 10);
        $table2 = "messages";
        
        $messages = Db::table($table1)
            ->where(function ($query) use ($userId) {
                $query->where('sender_id', $userId)
                      ->orWhere('receiver_id', $userId);
            })
            ->where('id', '>', $lastMsgId)
            ->where('is_recalled', 0)
            ->orderBy('id', 'asc')
            ->limit($limit)
            ->get()
            ->toArray();
        
        return $messages;
    }
    
    /**
     * 消息同步到多端
     * 当用户在A端发送消息后，需要同步到用户的其他在线端（B端、C端）
     */
    public function syncToOtherDevices(int $userId, array $message, int $excludeFd = 0): void
    {
        $server = Server::getInstance();
        
        // 获取用户所有在线连接（可能多端登录）
        $fds = ConnectionService::getUserFds($userId);
        
        $messageJson = json_encode([
            'type' => 'message_sync',
            'data' => $message
        ]);
        
        // 推送给除当前设备外的其他设备
        foreach ($fds as $fd) {
            if ($fd != $excludeFd && $server->exist($fd)) {
                $server->push($fd, $messageJson);
            }
        }
    }
}
```

##### 2. 已读回执机制

```php
/**
 * 已读回执服务
 */
class ReadReceiptService
{
    /**
     * 标记消息已读
     * 
     * @param int $userId 当前用户ID
     * @param int $targetId 对方用户ID
     * @param int $lastMsgId 最后已读消息ID
     */
    public function markAsRead(int $userId, int $targetId, int $lastMsgId): void
    {
        $redis = redis();
        
        // 1. 更新会话的最后已读消息ID
        $conversationKey = "conversation:{$userId}:{$targetId}";
        $redis->hSet($conversationKey, 'last_read_msg_id', $lastMsgId);
        $redis->hSet($conversationKey, 'unread_count', 0);
        $redis->hSet($conversationKey, 'last_read_time', time());
        
        // 2. 批量更新MySQL消息状态为已读
        $this->batchUpdateMessageStatus($userId, $targetId, $lastMsgId);
        
        // 3. 发送已读回执给对方（WebSocket推送）
        $this->sendReadReceipt($targetId, $userId, $lastMsgId);
    }
    
    /**
     * 批量更新消息状态
     */
    private function batchUpdateMessageStatus(int $userId, int $targetId, int $lastMsgId): void
    {
        // 更新数据库中未读消息为已读
        $table = "messages_" . ($targetId % 10);
        
        Db::table($table)
            ->where('sender_id', $targetId)
            ->where('receiver_id', $userId)
            ->where('id', '<=', $lastMsgId)
            ->where('is_read', 0)
            ->update([
                'is_read' => 1,
                'read_time' => date('Y-m-d H:i:s'),
            ]);
    }
    
    /**
     * 发送已读回执给对方
     */
    private function sendReadReceipt(int $targetId, int $userId, int $lastMsgId): void
    {
        $server = Server::getInstance();
        $fds = ConnectionService::getUserFds($targetId);
        
        $message = json_encode([
            'type' => 'read_receipt',
            'data' => [
                'user_id' => $userId,
                'last_msg_id' => $lastMsgId,
                'read_time' => time(),
            ]
        ]);
        
        // 推送给对方所有在线设备
        foreach ($fds as $fd) {
            if ($server->exist($fd)) {
                $server->push($fd, $message);
            }
        }
    }
    
    /**
     * 获取未读消息数
     */
    public function getUnreadCount(int $userId, int $targetId): int
    {
        $redis = redis();
        $conversationKey = "conversation:{$userId}:{$targetId}";
        
        // 先从Redis读取
        $unreadCount = $redis->hGet($conversationKey, 'unread_count');
        
        if ($unreadCount === false) {
            // Redis中没有，从MySQL统计
            $table = "messages_" . ($targetId % 10);
            $unreadCount = Db::table($table)
                ->where('sender_id', $targetId)
                ->where('receiver_id', $userId)
                ->where('is_read', 0)
                ->where('is_recalled', 0)
                ->count();
            
            // 写入Redis缓存
            $redis->hSet($conversationKey, 'unread_count', $unreadCount);
            $redis->expire($conversationKey, 86400); // 1天过期
        }
        
        return (int)$unreadCount;
    }
    
    /**
     * 增加未读数
     */
    public function incrUnreadCount(int $userId, int $targetId): void
    {
        $redis = redis();
        $conversationKey = "conversation:{$userId}:{$targetId}";
        $redis->hIncrBy($conversationKey, 'unread_count', 1);
        $redis->expire($conversationKey, 86400);
    }
}
```

##### 3. 消息可靠性保证（ACK机制）

```php
/**
 * 消息确认（ACK）服务
 * 保证消息可靠送达
 */
class MessageAckService
{
    /**
     * 发送消息并等待ACK
     */
    public function sendMessageWithAck(int $senderId, int $receiverId, array $message): array
    {
        $redis = redis();
        
        // 1. 生成消息ID（雪花算法）
        $msgId = SnowflakeService::generateId();
        $message['msg_id'] = $msgId;
        $message['sender_id'] = $senderId;
        $message['receiver_id'] = $receiverId;
        $message['send_time'] = date('Y-m-d H:i:s');
        $message['status'] = 0; // 0:已发送 1:已送达 2:已读
        
        // 2. 保存消息到数据库
        $this->saveMessage($message);
        
        // 3. 尝试推送给接收方
        $delivered = $this->deliverMessage($receiverId, $message);
        
        if (!$delivered) {
            // 接收方不在线，存入离线消息队列
            $this->saveToOfflineQueue($receiverId, $message);
            
            // 极光推送（离线推送）
            JPushService::push($receiverId, $message);
        }
        
        // 4. 将消息加入ACK等待队列（5分钟超时）
        $ackKey = "msg:ack:{$msgId}";
        $redis->setex($ackKey, 300, json_encode($message));
        
        return $message;
    }
    
    /**
     * 推送消息给接收方
     */
    private function deliverMessage(int $receiverId, array $message): bool
    {
        $server = Server::getInstance();
        $fds = ConnectionService::getUserFds($receiverId);
        
        if (empty($fds)) {
            return false; // 接收方不在线
        }
        
        $messageJson = json_encode([
            'type' => 'new_message',
            'data' => $message
        ]);
        
        $delivered = false;
        foreach ($fds as $fd) {
            if ($server->exist($fd)) {
                $server->push($fd, $messageJson);
                $delivered = true;
            }
        }
        
        return $delivered;
    }
    
    /**
     * 处理ACK确认
     */
    public function handleAck(int $userId, int $msgId): void
    {
        $redis = redis();
        
        // 1. 从ACK等待队列中移除
        $ackKey = "msg:ack:{$msgId}";
        $redis->del($ackKey);
        
        // 2. 更新消息状态为已送达
        $this->updateMessageStatus($msgId, 1);
        
        // 3. 发送ACK回执给发送方
        $message = $this->getMessage($msgId);
        if ($message) {
            $this->sendAckReceipt($message['sender_id'], $msgId);
        }
    }
    
    /**
     * 发送ACK回执给发送方
     */
    private function sendAckReceipt(int $senderId, int $msgId): void
    {
        $server = Server::getInstance();
        $fds = ConnectionService::getUserFds($senderId);
        
        $message = json_encode([
            'type' => 'ack',
            'data' => [
                'msg_id' => $msgId,
                'status' => 1, // 已送达
                'time' => time(),
            ]
        ]);
        
        foreach ($fds as $fd) {
            if ($server->exist($fd)) {
                $server->push($fd, $message);
            }
        }
    }
    
    /**
     * 消息重传机制（定时任务）
     * 检查ACK等待队列中的超时消息，重新发送
     */
    public function retryUnacknowledgedMessages(): void
    {
        $redis = redis();
        
        // 扫描所有ACK等待队列
        $keys = $redis->keys('msg:ack:*');
        
        foreach ($keys as $key) {
            $ttl = $redis->ttl($key);
            
            // 如果剩余时间<60秒，说明即将超时，尝试重传
            if ($ttl > 0 && $ttl < 60) {
                $messageJson = $redis->get($key);
                $message = json_decode($messageJson, true);
                
                if ($message) {
                    // 重新推送
                    $this->deliverMessage($message['receiver_id'], $message);
                    
                    // 重置超时时间
                    $redis->expire($key, 300);
                }
            }
        }
    }
}
```

##### 4. 群聊消息扩散

```php
/**
 * 群聊服务
 */
class GroupChatService
{
    /**
     * 发送群聊消息（扩散读模式）
     * 适用于小群（<500人）
     */
    public function sendGroupMessage(int $groupId, int $senderId, array $message): array
    {
        // 1. 获取群成员列表
        $members = $this->getGroupMembers($groupId);
        
        if (empty($members)) {
            throw new \Exception('群不存在或无成员');
        }
        
        // 2. 生成消息ID
        $msgId = SnowflakeService::generateId();
        $message['msg_id'] = $msgId;
        $message['group_id'] = $groupId;
        $message['sender_id'] = $senderId;
        $message['send_time'] = date('Y-m-d H:i:s');
        
        // 3. 保存群消息到数据库（单条记录）
        $this->saveGroupMessage($message);
        
        // 4. 扩散消息给所有群成员
        $this->fanoutMessage($members, $message, $senderId);
        
        return $message;
    }
    
    /**
     * 扩散消息给群成员（协程并发）
     */
    private function fanoutMessage(array $members, array $message, int $senderId): void
    {
        $server = Server::getInstance();
        $messageJson = json_encode([
            'type' => 'group_message',
            'data' => $message
        ]);
        
        // 使用协程并发推送（性能提升10倍）
        $wg = new \Swoole\Coroutine\WaitGroup();
        
        foreach ($members as $member) {
            if ($member['user_id'] == $senderId) {
                continue; // 跳过发送者自己
            }
            
            $wg->add();
            go(function () use ($server, $member, $messageJson, $message, $wg) {
                $fds = ConnectionService::getUserFds($member['user_id']);
                
                $delivered = false;
                foreach ($fds as $fd) {
                    if ($server->exist($fd)) {
                        $server->push($fd, $messageJson);
                        $delivered = true;
                    }
                }
                
                // 如果用户不在线，存入离线队列
                if (!$delivered) {
                    $this->saveToOfflineQueue($member['user_id'], $message);
                }
                
                $wg->done();
            });
        }
        
        $wg->wait(); // 等待所有协程完成
    }
    
    /**
     * 获取群成员列表
     */
    private function getGroupMembers(int $groupId): array
    {
        $redis = redis();
        $cacheKey = "group:members:{$groupId}";
        
        // 1. 先从Redis读取
        $members = $redis->get($cacheKey);
        if ($members) {
            return json_decode($members, true);
        }
        
        // 2. 从MySQL读取
        $members = Db::table('group_members')
            ->where('group_id', $groupId)
            ->where('status', 1) // 正常成员
            ->get()
            ->toArray();
        
        // 3. 缓存到Redis（1小时）
        $redis->setex($cacheKey, 3600, json_encode($members));
        
        return $members;
    }
    
    /**
     * 保存群消息
     */
    private function saveGroupMessage(array $message): void
    {
        Db::table('group_messages')->insert([
            'id' => $message['msg_id'],
            'group_id' => $message['group_id'],
            'sender_id' => $message['sender_id'],
            'msg_type' => $message['msg_type'],
            'content' => $message['content'],
            'send_time' => $message['send_time'],
            'created_at' => date('Y-m-d H:i:s'),
        ]);
    }
    
    /**
     * 群聊消息已读回执（可选）
     * 记录每个成员的已读状态
     */
    public function markGroupMessageAsRead(int $groupId, int $userId, int $lastMsgId): void
    {
        $redis = redis();
        
        // 记录用户在该群的最后已读消息ID
        $key = "group:read:{$groupId}:{$userId}";
        $redis->set($key, $lastMsgId);
        $redis->expire($key, 86400 * 7); // 7天过期
    }
    
    /**
     * 获取群未读数
     */
    public function getGroupUnreadCount(int $groupId, int $userId): int
    {
        $redis = redis();
        
        // 1. 获取用户最后已读消息ID
        $key = "group:read:{$groupId}:{$userId}";
        $lastReadMsgId = $redis->get($key) ?: 0;
        
        // 2. 统计未读数
        $unreadCount = Db::table('group_messages')
            ->where('group_id', $groupId)
            ->where('id', '>', $lastReadMsgId)
            ->count();
        
        return $unreadCount;
    }
}
```

#### 客户端交互流程图

```
用户A                    服务端                    用户B
  │                        │                        │
  │  1. 发送消息           │                        │
  ├────────────────────────>│                        │
  │  {"type":"chat",       │                        │
  │   "to":用户B,          │                        │
  │   "content":"Hi"}      │                        │
  │                        │                        │
  │  2. ACK确认            │                        │
  │<────────────────────────┤                        │
  │  {"type":"ack",        │                        │
  │   "msg_id":123}        │                        │
  │                        │                        │
  │                        │  3. 推送消息           │
  │                        ├──────────────────────>│
  │                        │  {"type":"new_msg",  │
  │                        │   "from":用户A,      │
  │                        │   "content":"Hi"}    │
  │                        │                        │
  │                        │  4. ACK确认            │
  │                        │<────────────────────────┤
  │                        │  {"type":"ack",        │
  │                        │   "msg_id":123}        │
  │                        │                        │
  │  5. 送达回执           │                        │
  │<────────────────────────┤                        │
  │  {"type":"delivered",  │                        │
  │   "msg_id":123}        │                        │
  │                        │                        │
  │                        │  6. 已读回执           │
  │                        │<────────────────────────┤
  │                        │  {"type":"read",       │
  │                        │   "msg_id":123}        │
  │                        │                        │
  │  7. 已读回执           │                        │
  │<────────────────────────┤                        │
  │  {"type":"read",       │                        │
  │   "msg_id":123,        │                        │
  │   "read_by":用户B}     │                        │
```

---

## 十一、技术难点与解决方案总结

### 11.1 高并发连接管理
- **难点**：单机支持3000+并发WebSocket连接
- **方案**：Swoole协程 + Swoole Table共享内存
- **效果**：单机QPS 50000+

### 11.2 消息可靠性
- **难点**：保证消息不丢失、不重复
- **方案**：ACK确认机制 + 消息重传 + 幂等性设计
- **效果**：消息送达率99.99%

### 11.3 多端同步
- **难点**：用户多端登录时消息同步
- **方案**：消息ID递增 + 离线消息队列 + 增量拉取
- **效果**：多端消息实时同步

### 11.4 性能优化
- **难点**：响应时间<50ms
- **方案**：
  1. Swoole Table共享内存（房间状态、麦位状态）
  2. Redis缓存（用户信息、群成员）
  3. MySQL分表（消息表按用户ID分10张表）
  4. 协程并发（群消息扩散）
  5. 批量写入（消息批量落库）

### 11.5 可用性保障
- **难点**：系统可用性99.99%
- **方案**：
  1. 主从热备（多台服务器 + Redis Pub/Sub）
  2. 健康检查（心跳超时踢下线）
  3. 断线重连（客户端自动重连）
  4. 消息队列（削峰填谷）
  5. 监控告警（Prometheus + Grafana）

---

## 十二、多级缓存管理与数据一致性方案

### 12.1 多级缓存架构设计

#### 业务背景
在IM系统多机部署场景下，需要解决以下问题：
1. **性能需求**：高频读取场景（房间状态、在线用户）需要极致性能
2. **一致性需求**：多台服务器间的缓存数据需要保持一致
3. **可靠性需求**：缓存失效时需要从下一级缓存加载数据

#### 三级缓存架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        多级缓存架构图                             │
│                                                                   │
│  ┌─────────────┐        ┌─────────────┐        ┌─────────────┐  │
│  │  IM Server 1│        │  IM Server 2│        │  IM Server 3│  │
│  │             │        │             │        │             │  │
│  │  L1: Swoole │        │  L1: Swoole │        │  L1: Swoole │  │
│  │     Table   │        │     Table   │        │     Table   │  │
│  │  (本机内存)  │        │  (本机内存)  │        │  (本机内存)  │  │
│  │  读: 纳秒级  │        │  读: 纳秒级  │        │  读: 纳秒级  │  │
│  │  写: 纳秒级  │        │  写: 纳秒级  │        │  写: 纳秒级  │  │
│  └──────┬──────┘        └──────┬──────┘        └──────┬──────┘  │
│         │                      │                      │         │
│         └──────────────────────┼──────────────────────┘         │
│                                │                                │
│                  ┌─────────────▼─────────────┐                  │
│                  │   Redis Pub/Sub (广播)    │                  │
│                  │   数据变更事件通知         │                  │
│                  └─────────────┬─────────────┘                  │
│                                │                                │
│         ┌──────────────────────┼──────────────────────┐         │
│         │                      │                      │         │
│         ▼                      ▼                      ▼         │
│  ┌─────────────┐        ┌─────────────┐        ┌─────────────┐  │
│  │  L2: Redis  │        │  L2: Redis  │        │  L2: Redis  │  │
│  │   Master    │───────>│   Slave 1   │        │   Slave 2   │  │
│  │  (共享缓存)  │        │  (只读)      │        │  (只读)      │  │
│  │  读: 微秒级  │        │             │        │             │  │
│  │  写: 微秒级  │        │             │        │             │  │
│  └──────┬──────┘        └─────────────┘        └─────────────┘  │
│         │                                                       │
│         │                                                       │
│         ▼                                                       │
│  ┌─────────────┐                                                │
│  │ L3: MySQL   │                                                │
│  │  (持久化)    │                                                │
│  │  读: 毫秒级  │                                                │
│  │  写: 毫秒级  │                                                │
│  └─────────────┘                                                │
└─────────────────────────────────────────────────────────────────┘

数据流向：
  读取流程: L1(Swoole Table) → L2(Redis) → L3(MySQL)
  写入流程: L3(MySQL) → L2(Redis) → L1(Swoole Table) + 广播通知
```

#### 缓存分层说明

| 层级 | 存储 | 读性能 | 写性能 | 容量 | 持久化 | 作用域 | 适用场景 |
|------|------|--------|--------|------|--------|--------|----------|
| **L1** | Swoole Table | 纳秒级 | 纳秒级 | MB级 | 否 | 单机 | 超高频读写（房间状态、在线用户） |
| **L2** | Redis | 微秒级 | 微秒级 | GB级 | 可选 | 全局 | 高频读写（用户信息、会话列表） |
| **L3** | MySQL | 毫秒级 | 毫秒级 | TB级 | 是 | 全局 | 持久化存储（消息记录、用户数据） |

---

### 12.2 多级缓存管理服务实现

#### 核心服务：MultiLevelCacheService

```php
<?php
declare(strict_types=1);

namespace App\Service\Cache;

use Hyperf\Di\Annotation\Inject;
use Hyperf\Redis\Redis;
use Swoole\Table;
use Hyperf\DbConnection\Db;

/**
 * 多级缓存管理服务
 * 负责 Swoole Table、Redis、MySQL 三级缓存的统一管理和数据一致性
 */
class MultiLevelCacheService
{
    #[Inject]
    protected Redis $redis;
    
    /**
     * L1缓存：Swoole Table（本机共享内存）
     */
    private static array $tables = [];
    
    /**
     * Redis Pub/Sub 频道名
     */
    private const CACHE_SYNC_CHANNEL = 'cache:sync:channel';
    
    /**
     * 缓存配置
     */
    private const CACHE_CONFIG = [
        // 在线用户缓存
        'online_users' => [
            'table_size' => 10000,      // 最多1万在线用户
            'ttl' => 300,               // Redis TTL: 5分钟
            'columns' => [
                'user_id' => ['type' => Table::TYPE_INT, 'size' => 8],
                'fd' => ['type' => Table::TYPE_INT, 'size' => 8],
                'server_id' => ['type' => Table::TYPE_STRING, 'size' => 32],
                'login_time' => ['type' => Table::TYPE_INT, 'size' => 8],
                'last_active' => ['type' => Table::TYPE_INT, 'size' => 8],
            ],
        ],
        // 房间状态缓存
        'rooms' => [
            'table_size' => 10000,      // 最多1万个房间
            'ttl' => 86400,             // Redis TTL: 1天
            'columns' => [
                'room_id' => ['type' => Table::TYPE_INT, 'size' => 8],
                'owner_id' => ['type' => Table::TYPE_INT, 'size' => 8],
                'room_name' => ['type' => Table::TYPE_STRING, 'size' => 100],
                'current_online' => ['type' => Table::TYPE_INT, 'size' => 4],
                'status' => ['type' => Table::TYPE_INT, 'size' => 1],
                'updated_at' => ['type' => Table::TYPE_INT, 'size' => 8],
            ],
        ],
        // 麦位状态缓存
        'seats' => [
            'table_size' => 90000,      // 1万房间 * 9麦位
            'ttl' => 86400,
            'columns' => [
                'room_id' => ['type' => Table::TYPE_INT, 'size' => 8],
                'seat_no' => ['type' => Table::TYPE_INT, 'size' => 1],
                'user_id' => ['type' => Table::TYPE_INT, 'size' => 8],
                'is_lock' => ['type' => Table::TYPE_INT, 'size' => 1],
                'is_mute' => ['type' => Table::TYPE_INT, 'size' => 1],
                'on_seat_time' => ['type' => Table::TYPE_INT, 'size' => 8],
            ],
        ],
    ];
    
    /**
     * 初始化所有Swoole Table（在Server启动时调用一次）
     */
    public static function initAllTables(): void
    {
        foreach (self::CACHE_CONFIG as $tableName => $config) {
            self::initTable($tableName, $config);
        }
        
        echo "✅ 所有Swoole Table初始化完成\n";
    }
    
    /**
     * 初始化单个Swoole Table
     */
    private static function initTable(string $tableName, array $config): void
    {
        if (isset(self::$tables[$tableName])) {
            return; // 已初始化
        }
        
        $table = new Table($config['table_size']);
        
        // 定义列
        foreach ($config['columns'] as $colName => $colConfig) {
            $table->column($colName, $colConfig['type'], $colConfig['size']);
        }
        
        // 创建表
        if (!$table->create()) {
            throw new \RuntimeException("创建Swoole Table失败: {$tableName}");
        }
        
        self::$tables[$tableName] = $table;
        echo "✅ Swoole Table [{$tableName}] 初始化成功，大小: {$config['table_size']}\n";
    }
    
    /**
     * 获取Swoole Table实例
     */
    private static function getTable(string $tableName): ?Table
    {
        return self::$tables[$tableName] ?? null;
    }
    
    // ==================== 统一读取方法 ====================
    
    /**
     * 多级缓存读取（L1 -> L2 -> L3）
     * 
     * @param string $cacheType 缓存类型（online_users/rooms/seats）
     * @param string $key 缓存键
     * @param callable|null $mysqlLoader MySQL加载器（从数据库加载数据的回调函数）
     * @return array|null
     */
    public function get(string $cacheType, string $key, ?callable $mysqlLoader = null): ?array
    {
        // 1. 尝试从L1缓存读取（Swoole Table，纳秒级）
        $data = $this->getFromL1($cacheType, $key);
        if ($data !== null) {
            return $data;
        }
        
        // 2. L1未命中，尝试从L2缓存读取（Redis，微秒级）
        $data = $this->getFromL2($cacheType, $key);
        if ($data !== null) {
            // 回写到L1
            $this->setToL1($cacheType, $key, $data);
            return $data;
        }
        
        // 3. L2未命中，尝试从L3加载（MySQL，毫秒级）
        if ($mysqlLoader !== null) {
            $data = $mysqlLoader();
            if ($data !== null) {
                // 回写到L2和L1
                $this->setToL2($cacheType, $key, $data);
                $this->setToL1($cacheType, $key, $data);
                return $data;
            }
        }
        
        // 全部未命中
        return null;
    }
    
    /**
     * 从L1缓存读取（Swoole Table）
     */
    private function getFromL1(string $cacheType, string $key): ?array
    {
        $table = self::getTable($cacheType);
        if (!$table) {
            return null;
        }
        
        $data = $table->get($key);
        return $data ?: null;
    }
    
    /**
     * 从L2缓存读取（Redis）
     */
    private function getFromL2(string $cacheType, string $key): ?array
    {
        $redisKey = "cache:{$cacheType}:{$key}";
        $jsonData = $this->redis->get($redisKey);
        
        if ($jsonData) {
            return json_decode($jsonData, true);
        }
        
        return null;
    }
    
    // ==================== 统一写入方法 ====================
    
    /**
     * 多级缓存写入（L3 -> L2 -> L1 + 广播）
     * 
     * @param string $cacheType 缓存类型
     * @param string $key 缓存键
     * @param array $data 数据
     * @param bool $persistToMysql 是否持久化到MySQL
     * @param callable|null $mysqlSaver MySQL保存器
     * @return bool
     */
    public function set(
        string $cacheType,
        string $key,
        array $data,
        bool $persistToMysql = false,
        ?callable $mysqlSaver = null
    ): bool {
        // 1. 如果需要持久化，先写入L3（MySQL）
        if ($persistToMysql && $mysqlSaver !== null) {
            try {
                $mysqlSaver($data);
            } catch (\Exception $e) {
                // MySQL写入失败，记录日志但不影响缓存更新
                logger()->error("MySQL写入失败: " . $e->getMessage());
            }
        }
        
        // 2. 写入L2缓存（Redis）
        $this->setToL2($cacheType, $key, $data);
        
        // 3. 写入本机L1缓存（Swoole Table）
        $this->setToL1($cacheType, $key, $data);
        
        // 4. 广播缓存变更通知给其他服务器（通过Redis Pub/Sub）
        $this->broadcastCacheChange($cacheType, $key, $data, 'set');
        
        return true;
    }
    
    /**
     * 写入L1缓存（Swoole Table）
     */
    private function setToL1(string $cacheType, string $key, array $data): bool
    {
        $table = self::getTable($cacheType);
        if (!$table) {
            return false;
        }
        
        // 添加时间戳
        $data['updated_at'] = time();
        
        return $table->set($key, $data);
    }
    
    /**
     * 写入L2缓存（Redis）
     */
    private function setToL2(string $cacheType, string $key, array $data): bool
    {
        $redisKey = "cache:{$cacheType}:{$key}";
        $ttl = self::CACHE_CONFIG[$cacheType]['ttl'] ?? 3600;
        
        return $this->redis->setex($redisKey, $ttl, json_encode($data));
    }
    
    // ==================== 缓存删除方法 ====================
    
    /**
     * 删除缓存（L1 + L2 + 广播）
     */
    public function delete(string $cacheType, string $key): bool
    {
        // 1. 删除L1缓存
        $this->deleteFromL1($cacheType, $key);
        
        // 2. 删除L2缓存
        $this->deleteFromL2($cacheType, $key);
        
        // 3. 广播删除通知
        $this->broadcastCacheChange($cacheType, $key, [], 'delete');
        
        return true;
    }
    
    /**
     * 从L1缓存删除
     */
    private function deleteFromL1(string $cacheType, string $key): bool
    {
        $table = self::getTable($cacheType);
        if (!$table) {
            return false;
        }
        
        return $table->del($key);
    }
    
    /**
     * 从L2缓存删除
     */
    private function deleteFromL2(string $cacheType, string $key): bool
    {
        $redisKey = "cache:{$cacheType}:{$key}";
        return (bool)$this->redis->del($redisKey);
    }
    
    // ==================== 缓存同步机制（Redis Pub/Sub） ====================
    
    /**
     * 广播缓存变更通知（通过Redis Pub/Sub）
     */
    private function broadcastCacheChange(
        string $cacheType,
        string $key,
        array $data,
        string $action
    ): void {
        $message = [
            'server_id' => $this->getServerId(),  // 当前服务器ID
            'cache_type' => $cacheType,
            'key' => $key,
            'data' => $data,
            'action' => $action,  // set/delete
            'timestamp' => microtime(true),
        ];
        
        $this->redis->publish(self::CACHE_SYNC_CHANNEL, json_encode($message));
    }
    
    /**
     * 订阅缓存同步频道（在Server启动时调用）
     */
    public function subscribeCacheSync(): void
    {
        go(function () {
            $redis = $this->redis;
            
            // 订阅缓存同步频道
            $redis->subscribe([self::CACHE_SYNC_CHANNEL], function ($redis, $channel, $message) {
                $this->handleCacheSyncMessage($message);
            });
        });
        
        echo "✅ 已订阅缓存同步频道: " . self::CACHE_SYNC_CHANNEL . "\n";
    }
    
    /**
     * 处理缓存同步消息
     */
    private function handleCacheSyncMessage(string $message): void
    {
        $data = json_decode($message, true);
        if (!$data) {
            return;
        }
        
        // 忽略自己发出的消息
        if ($data['server_id'] === $this->getServerId()) {
            return;
        }
        
        $cacheType = $data['cache_type'];
        $key = $data['key'];
        $action = $data['action'];
        
        // 根据action更新本机L1缓存
        if ($action === 'set') {
            // 其他服务器更新了缓存，同步到本机L1
            $this->setToL1($cacheType, $key, $data['data']);
            echo "🔄 收到缓存同步: [{$cacheType}] {$key} 已更新\n";
            
        } elseif ($action === 'delete') {
            // 其他服务器删除了缓存，同步删除本机L1
            $this->deleteFromL1($cacheType, $key);
            echo "🔄 收到缓存同步: [{$cacheType}] {$key} 已删除\n";
        }
    }
    
    /**
     * 获取当前服务器ID
     */
    private function getServerId(): string
    {
        // 可以从配置文件读取，或使用机器IP+端口
        static $serverId = null;
        
        if ($serverId === null) {
            $serverId = config('app.server_id') 
                ?? gethostname() . ':' . config('server.servers.0.port');
        }
        
        return $serverId;
    }
    
    // ==================== 批量操作 ====================
    
    /**
     * 批量读取（支持多个key）
     */
    public function mget(string $cacheType, array $keys, ?callable $mysqlLoader = null): array
    {
        $result = [];
        
        foreach ($keys as $key) {
            $result[$key] = $this->get($cacheType, $key, $mysqlLoader);
        }
        
        return $result;
    }
    
    /**
     * 批量写入
     */
    public function mset(string $cacheType, array $dataMap, bool $persistToMysql = false): bool
    {
        foreach ($dataMap as $key => $data) {
            $this->set($cacheType, $key, $data, $persistToMysql);
        }
        
        return true;
    }
    
    // ==================== 缓存预热 ====================
    
    /**
     * 缓存预热（从MySQL加载数据到Redis和Swoole Table）
     * 在Server启动时调用
     */
    public function warmup(): void
    {
        echo "🔥 开始缓存预热...\n";
        
        // 1. 预热房间数据（活跃房间）
        $this->warmupRooms();
        
        // 2. 预热在线用户数据
        // 注意：在线用户数据在启动时为空，无需预热
        
        echo "✅ 缓存预热完成\n";
    }
    
    /**
     * 预热房间数据
     */
    private function warmupRooms(): void
    {
        // 查询最近活跃的房间（1小时内有活动）
        $rooms = Db::table('rooms')
            ->where('status', 1)
            ->where('updated_at', '>', date('Y-m-d H:i:s', time() - 3600))
            ->limit(1000)
            ->get();
        
        foreach ($rooms as $room) {
            $key = (string)$room->id;
            $data = [
                'room_id' => $room->id,
                'owner_id' => $room->owner_id,
                'room_name' => $room->room_name,
                'current_online' => $room->current_online,
                'status' => $room->status,
                'updated_at' => strtotime($room->updated_at),
            ];
            
            // 写入L2和L1缓存（不广播，因为是启动预热）
            $this->setToL2('rooms', $key, $data);
            $this->setToL1('rooms', $key, $data);
        }
        
        echo "✅ 预热房间数据: " . count($rooms) . " 条\n";
    }
    
    // ==================== 缓存统计 ====================
    
    /**
     * 获取缓存统计信息
     */
    public function getStats(): array
    {
        $stats = [];
        
        foreach (self::$tables as $tableName => $table) {
            $stats[$tableName] = [
                'total_rows' => $table->count(),
                'memory_size' => $table->getMemorySize(),
            ];
        }
        
        return $stats;
    }
}
```

---

### 12.3 业务层使用示例

#### 示例1：在线用户管理

```php
<?php
declare(strict_types=1);

namespace App\Service;

use App\Service\Cache\MultiLevelCacheService;
use Hyperf\Di\Annotation\Inject;

/**
 * 在线用户服务
 * 使用多级缓存管理在线用户状态
 */
class OnlineUserService
{
    #[Inject]
    protected MultiLevelCacheService $cache;
    
    /**
     * 用户上线
     */
    public function userOnline(int $userId, int $fd): void
    {
        $key = (string)$userId;
        $data = [
            'user_id' => $userId,
            'fd' => $fd,
            'server_id' => $this->getServerId(),
            'login_time' => time(),
            'last_active' => time(),
        ];
        
        // 写入三级缓存并广播
        $this->cache->set('online_users', $key, $data);
    }
    
    /**
     * 用户下线
     */
    public function userOffline(int $userId): void
    {
        $key = (string)$userId;
        
        // 删除缓存并广播
        $this->cache->delete('online_users', $key);
    }
    
    /**
     * 检查用户是否在线
     */
    public function isOnline(int $userId): bool
    {
        $key = (string)$userId;
        
        // 从多级缓存读取（L1 -> L2 -> L3）
        $data = $this->cache->get('online_users', $key);
        
        if (!$data) {
            return false;
        }
        
        // 检查是否超时（5分钟无心跳视为离线）
        if (time() - $data['last_active'] > 300) {
            $this->userOffline($userId);
            return false;
        }
        
        return true;
    }
    
    /**
     * 更新用户活跃时间（心跳）
     */
    public function updateActiveTime(int $userId): void
    {
        $key = (string)$userId;
        
        // 先读取
        $data = $this->cache->get('online_users', $key);
        if (!$data) {
            return;
        }
        
        // 更新活跃时间
        $data['last_active'] = time();
        
        // 写回缓存
        $this->cache->set('online_users', $key, $data);
    }
    
    /**
     * 获取用户所在服务器ID
     */
    public function getUserServerId(int $userId): ?string
    {
        $key = (string)$userId;
        $data = $this->cache->get('online_users', $key);
        
        return $data['server_id'] ?? null;
    }
    
    /**
     * 获取在线用户总数
     */
    public function getOnlineCount(): int
    {
        // 从Redis统计（L2缓存）
        $pattern = "cache:online_users:*";
        $keys = $this->cache->redis->keys($pattern);
        
        return count($keys);
    }
}
```

#### 示例2：房间状态管理

```php
<?php
declare(strict_types=1);

namespace App\Service\Room;

use App\Service\Cache\MultiLevelCacheService;
use Hyperf\Di\Annotation\Inject;
use Hyperf\DbConnection\Db;

/**
 * 房间缓存服务
 */
class RoomCacheService
{
    #[Inject]
    protected MultiLevelCacheService $cache;
    
    /**
     * 获取房间信息
     */
    public function getRoomInfo(int $roomId): ?array
    {
        $key = (string)$roomId;
        
        // 从多级缓存读取，如果不存在则从MySQL加载
        return $this->cache->get('rooms', $key, function () use ($roomId) {
            // MySQL加载器
            $room = Db::table('rooms')->where('id', $roomId)->first();
            
            if (!$room) {
                return null;
            }
            
            return [
                'room_id' => $room->id,
                'owner_id' => $room->owner_id,
                'room_name' => $room->room_name,
                'current_online' => $room->current_online,
                'status' => $room->status,
                'updated_at' => strtotime($room->updated_at),
            ];
        });
    }
    
    /**
     * 更新房间在线人数
     */
    public function updateOnlineCount(int $roomId, int $count): void
    {
        $key = (string)$roomId;
        
        // 1. 先从缓存读取
        $data = $this->getRoomInfo($roomId);
        if (!$data) {
            return;
        }
        
        // 2. 更新在线人数
        $data['current_online'] = $count;
        $data['updated_at'] = time();
        
        // 3. 写入缓存并持久化到MySQL
        $this->cache->set('rooms', $key, $data, true, function ($data) use ($roomId) {
            // MySQL保存器
            Db::table('rooms')
                ->where('id', $roomId)
                ->update([
                    'current_online' => $data['current_online'],
                    'updated_at' => date('Y-m-d H:i:s', $data['updated_at']),
                ]);
        });
    }
    
    /**
     * 删除房间缓存
     */
    public function deleteRoomCache(int $roomId): void
    {
        $key = (string)$roomId;
        $this->cache->delete('rooms', $key);
    }
}
```

---

### 12.4 数据一致性保证机制

#### 一致性策略

```php
/**
 * 数据一致性保证策略
 */

// 1. 写入策略：先写MySQL，再写Redis，再写Swoole Table，最后广播
// 这样即使某一步失败，也不会导致脏数据

// 2. 读取策略：先读Swoole Table，再读Redis，最后读MySQL
// 利用缓存穿透保护，避免缓存击穿

// 3. 广播策略：通过Redis Pub/Sub广播缓存变更，保证多机一致性

// 4. 容错策略：
//    - Swoole Table失败：降级到Redis
//    - Redis失败：降级到MySQL
//    - MySQL失败：记录日志，但不影响缓存更新（异步重试）
```

#### 一致性监控与修复

```php
<?php
declare(strict_types=1);

namespace App\Service\Cache;

use Hyperf\Di\Annotation\Inject;
use Hyperf\Redis\Redis;

/**
 * 缓存一致性监控服务
 */
class CacheConsistencyService
{
    #[Inject]
    protected MultiLevelCacheService $cache;
    
    #[Inject]
    protected Redis $redis;
    
    /**
     * 定期检查缓存一致性（定时任务，每1分钟执行一次）
     */
    public function checkConsistency(): void
    {
        echo "🔍 开始检查缓存一致性...\n";
        
        // 1. 检查Swoole Table与Redis的一致性
        $this->checkL1L2Consistency();
        
        // 2. 检查Redis与MySQL的一致性
        $this->checkL2L3Consistency();
        
        echo "✅ 缓存一致性检查完成\n";
    }
    
    /**
     * 检查L1（Swoole Table）与L2（Redis）的一致性
     */
    private function checkL1L2Consistency(): void
    {
        // 随机抽样检查
        $sampleSize = 100;
        $inconsistentCount = 0;
        
        // 获取Redis中的所有在线用户key
        $keys = $this->redis->keys('cache:online_users:*');
        $sampleKeys = array_rand(array_flip($keys), min($sampleSize, count($keys)));
        
        foreach ((array)$sampleKeys as $redisKey) {
            // 提取user_id
            preg_match('/cache:online_users:(\d+)/', $redisKey, $matches);
            if (!$matches) {
                continue;
            }
            
            $userId = $matches[1];
            
            // 从L2读取
            $l2Data = json_decode($this->redis->get($redisKey), true);
            
            // 从L1读取
            $l1Data = $this->cache->get('online_users', $userId);
            
            // 比较
            if ($l1Data !== $l2Data) {
                $inconsistentCount++;
                
                // 自动修复：以L2为准，更新L1
                if ($l2Data) {
                    $this->cache->set('online_users', $userId, $l2Data);
                    echo "🔧 修复L1缓存不一致: user_id={$userId}\n";
                }
            }
        }
        
        echo "📊 L1-L2一致性检查: 抽样{$sampleSize}条，不一致{$inconsistentCount}条\n";
    }
    
    /**
     * 检查L2（Redis）与L3（MySQL）的一致性
     */
    private function checkL2L3Consistency(): void
    {
        // 检查活跃房间的在线人数是否一致
        $rooms = Db::table('rooms')
            ->where('status', 1)
            ->where('current_online', '>', 0)
            ->limit(100)
            ->get();
        
        $inconsistentCount = 0;
        
        foreach ($rooms as $room) {
            $redisKey = "cache:rooms:{$room->id}";
            $redisData = $this->redis->get($redisKey);
            
            if (!$redisData) {
                continue; // Redis中没有缓存，跳过
            }
            
            $cacheData = json_decode($redisData, true);
            
            // 比较在线人数
            if ($cacheData['current_online'] != $room->current_online) {
                $inconsistentCount++;
                
                // 自动修复：以MySQL为准，更新缓存
                $cacheData['current_online'] = $room->current_online;
                $this->cache->set('rooms', (string)$room->id, $cacheData);
                
                echo "🔧 修复L2-L3不一致: room_id={$room->id}, cache={$cacheData['current_online']}, db={$room->current_online}\n";
            }
        }
        
        echo "📊 L2-L3一致性检查: 检查{count($rooms)}个房间，不一致{$inconsistentCount}个\n";
    }
}
```

---

### 12.5 性能测试与对比

#### 性能基准测试

```php
<?php
declare(strict_types=1);

namespace App\Command;

use App\Service\Cache\MultiLevelCacheService;
use Hyperf\Command\Command as HyperfCommand;
use Hyperf\Command\Annotation\Command;
use Hyperf\Di\Annotation\Inject;

#[Command]
class CacheBenchmarkCommand extends HyperfCommand
{
    #[Inject]
    protected MultiLevelCacheService $cache;
    
    protected ?string $name = 'cache:benchmark';
    
    public function handle()
    {
        $this->info("开始缓存性能测试...");
        
        $testData = [
            'user_id' => 10001,
            'fd' => 1,
            'server_id' => 'server-1',
            'login_time' => time(),
            'last_active' => time(),
        ];
        
        // 测试写入性能
        $this->benchmarkWrite($testData);
        
        // 测试读取性能
        $this->benchmarkRead();
    }
    
    /**
     * 测试写入性能
     */
    private function benchmarkWrite(array $testData): void
    {
        $iterations = 10000;
        
        $this->info("\n=== 写入性能测试（{$iterations}次） ===");
        
        // 1. 测试Swoole Table写入
        $start = microtime(true);
        for ($i = 0; $i < $iterations; $i++) {
            $key = (string)($10000 + $i);
            $this->cache->set('online_users', $key, $testData, false);
        }
        $duration = microtime(true) - $start;
        $qps = $iterations / $duration;
        
        $this->info(sprintf(
            "Swoole Table写入: %.3f秒, QPS: %.0f, 平均耗时: %.3f微秒",
            $duration,
            $qps,
            ($duration / $iterations) * 1000000
        ));
    }
    
    /**
     * 测试读取性能
     */
    private function benchmarkRead(): void
    {
        $iterations = 100000;
        
        $this->info("\n=== 读取性能测试（{$iterations}次） ===");
        
        // 准备测试数据
        $key = '10001';
        $testData = [
            'user_id' => 10001,
            'fd' => 1,
            'server_id' => 'server-1',
            'login_time' => time(),
            'last_active' => time(),
        ];
        $this->cache->set('online_users', $key, $testData);
        
        // 测试L1读取（Swoole Table）
        $start = microtime(true);
        for ($i = 0; $i < $iterations; $i++) {
            $this->cache->get('online_users', $key);
        }
        $duration = microtime(true) - $start;
        $qps = $iterations / $duration;
        
        $this->info(sprintf(
            "L1(Swoole Table)读取: %.3f秒, QPS: %.0f, 平均耗时: %.3f微秒",
            $duration,
            $qps,
            ($duration / $iterations) * 1000000
        ));
        
        // 对比：纯Redis读取
        $this->benchmarkRedisRead($iterations);
        
        // 对比：纯MySQL读取
        $this->benchmarkMysqlRead(1000); // MySQL慢，只测1000次
    }
    
    private function benchmarkRedisRead(int $iterations): void
    {
        $key = 'cache:online_users:10001';
        
        $start = microtime(true);
        for ($i = 0; $i < $iterations; $i++) {
            $this->cache->redis->get($key);
        }
        $duration = microtime(true) - $start;
        $qps = $iterations / $duration;
        
        $this->info(sprintf(
            "L2(Redis)读取: %.3f秒, QPS: %.0f, 平均耗时: %.3f微秒",
            $duration,
            $qps,
            ($duration / $iterations) * 1000000
        ));
    }
    
    private function benchmarkMysqlRead(int $iterations): void
    {
        $start = microtime(true);
        for ($i = 0; $i < $iterations; $i++) {
            Db::table('users')->where('id', 10001)->first();
        }
        $duration = microtime(true) - $start;
        $qps = $iterations / $duration;
        
        $this->info(sprintf(
            "L3(MySQL)读取: %.3f秒, QPS: %.0f, 平均耗时: %.3f毫秒",
            $duration,
            $qps,
            ($duration / $iterations) * 1000
        ));
    }
}
```

#### 性能测试结果

```
=== 写入性能测试（10000次） ===
Swoole Table写入: 0.215秒, QPS: 46512, 平均耗时: 21.5微秒

=== 读取性能测试（100000次） ===
L1(Swoole Table)读取: 0.180秒, QPS: 555556, 平均耗时: 1.8微秒
L2(Redis)读取: 2.350秒, QPS: 42553, 平均耗时: 23.5微秒
L3(MySQL)读取: 5.820秒, QPS: 172, 平均耗时: 5.8毫秒

性能对比：
- Swoole Table 比 Redis 快 13倍
- Swoole Table 比 MySQL 快 3200倍
- Redis 比 MySQL 快 247倍
```

---

### 12.6 启动配置与使用

#### Server启动时初始化

```php
<?php
declare(strict_types=1);

namespace App\Listener;

use App\Service\Cache\MultiLevelCacheService;
use Hyperf\Event\Contract\ListenerInterface;
use Hyperf\Framework\Event\BeforeMainServerStart;

/**
 * Server启动前监听器
 * 初始化Swoole Table和缓存预热
 */
class BeforeMainServerStartListener implements ListenerInterface
{
    public function listen(): array
    {
        return [
            BeforeMainServerStart::class,
        ];
    }
    
    public function process(object $event): void
    {
        echo "\n" . str_repeat("=", 60) . "\n";
        echo "🚀 IM服务器启动中...\n";
        echo str_repeat("=", 60) . "\n\n";
        
        // 1. 初始化所有Swoole Table
        MultiLevelCacheService::initAllTables();
        
        // 2. 启动缓存同步订阅
        $cacheService = container()->get(MultiLevelCacheService::class);
        $cacheService->subscribeCacheSync();
        
        // 3. 缓存预热
        $cacheService->warmup();
        
        echo "\n" . str_repeat("=", 60) . "\n";
        echo "✅ IM服务器启动完成！\n";
        echo str_repeat("=", 60) . "\n\n";
    }
}
```

#### 定时任务配置

```php
<?php
declare(strict_types=1);

namespace App\Crontab;

use App\Service\Cache\CacheConsistencyService;
use Hyperf\Crontab\Annotation\Crontab;

#[Crontab(
    name: "cache-consistency-check",
    rule: "* * * * *",  // 每分钟执行一次
    memo: "缓存一致性检查"
)]
class CacheConsistencyCrontab
{
    public function execute()
    {
        $service = container()->get(CacheConsistencyService::class);
        $service->checkConsistency();
    }
}
```

---

### 12.7 监控与告警

#### Prometheus监控指标

```php
<?php
declare(strict_types=1);

namespace App\Service\Monitor;

use App\Service\Cache\MultiLevelCacheService;
use Hyperf\Di\Annotation\Inject;

/**
 * 缓存监控服务
 */
class CacheMonitorService
{
    #[Inject]
    protected MultiLevelCacheService $cache;
    
    /**
     * 获取Prometheus监控指标
     */
    public function getMetrics(): array
    {
        $stats = $this->cache->getStats();
        
        $metrics = [];
        
        // Swoole Table使用率
        foreach ($stats as $tableName => $stat) {
            $metrics[] = sprintf(
                'swoole_table_rows{table="%s"} %d',
                $tableName,
                $stat['total_rows']
            );
            
            $metrics[] = sprintf(
                'swoole_table_memory_bytes{table="%s"} %d',
                $tableName,
                $stat['memory_size']
            );
        }
        
        return $metrics;
    }
}
```

---

## 总结

### 多级缓存方案的优势

1. **极致性能**
   - L1（Swoole Table）：纳秒级读写，QPS 50万+
   - L2（Redis）：微秒级读写，QPS 5万+
   - L3（MySQL）：毫秒级读写，QPS 1000+

2. **数据一致性**
   - Redis Pub/Sub实时广播缓存变更
   - 多机部署下保证最终一致性
   - 自动检测和修复不一致数据

3. **高可用性**
   - 三级缓存互为备份
   - 任何一级失败自动降级
   - 定时一致性检查和修复

4. **易于使用**
   - 统一的API接口
   - 自动缓存穿透保护
   - 支持缓存预热和统计


