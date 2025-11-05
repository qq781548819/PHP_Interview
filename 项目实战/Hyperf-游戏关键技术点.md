# Hyperf 游戏后台关键技术点

> 游戏开发中需要特别关注的核心技术点和最佳实践

---

## 一、WebSocket 实时通信

### 1.1 WebSocket 服务配置

#### config/autoload/server.php

```php
<?php
return [
    'mode' => SWOOLE_PROCESS,
    'servers' => [
        [
            'name' => 'http',
            'type' => Server::SERVER_HTTP,
            'host' => '0.0.0.0',
            'port' => 9501,
            'sock_type' => SWOOLE_SOCK_TCP,
            'callbacks' => [
                Event::ON_REQUEST => [Hyperf\HttpServer\Server::class, 'onRequest'],
            ],
        ],
        [
            'name' => 'ws',
            'type' => Server::SERVER_WEBSOCKET,
            'host' => '0.0.0.0',
            'port' => 9502,
            'sock_type' => SWOOLE_SOCK_TCP,
            'callbacks' => [
                Event::ON_HAND_SHAKE => [Hyperf\WebSocketServer\Server::class, 'onHandShake'],
                Event::ON_MESSAGE => [Hyperf\WebSocketServer\Server::class, 'onMessage'],
                Event::ON_CLOSE => [Hyperf\WebSocketServer\Server::class, 'onClose'],
            ],
            'settings' => [
                'heartbeat_check_interval' => 30,  // 心跳检测间隔
                'heartbeat_idle_time' => 60,       // 连接最大空闲时间
            ],
        ],
    ],
];
```

### 1.2 WebSocket 控制器实现

```php
<?php
namespace App\Controller\WebSocket;

use Hyperf\Contract\OnCloseInterface;
use Hyperf\Contract\OnMessageInterface;
use Hyperf\Contract\OnOpenInterface;
use Hyperf\Di\Annotation\Inject;
use Hyperf\WebSocketServer\Context;
use Swoole\Http\Request;
use Swoole\Server;
use Swoole\WebSocket\Frame;
use Swoole\WebSocket\Server as WebSocketServer;

class GameSocketController implements OnMessageInterface, OnOpenInterface, OnCloseInterface
{
    #[Inject]
    protected \App\Service\Game\GameSocketService $gameSocketService;
    
    /**
     * 连接建立时触发
     */
    public function onOpen(Server $server, Request $request): void
    {
        // 从URL参数获取token
        $token = $request->get['token'] ?? '';
        
        // 验证token，获取玩家信息
        $player = $this->validateToken($token);
        
        if (!$player) {
            $server->close($request->fd);
            return;
        }
        
        // 保存连接信息
        $this->gameSocketService->onPlayerConnect($request->fd, $player);
        
        // 发送欢迎消息
        $server->push($request->fd, json_encode([
            'event' => 'connected',
            'data' => [
                'player_id' => $player['id'],
                'nickname' => $player['nickname'],
            ],
        ]));
    }
    
    /**
     * 收到消息时触发
     */
    public function onMessage(Server $server, Frame $frame): void
    {
        $fd = $frame->fd;
        $data = json_decode($frame->data, true);
        
        if (!$data || !isset($data['event'])) {
            return;
        }
        
        // 获取玩家信息
        $player = $this->gameSocketService->getPlayerByFd($fd);
        
        if (!$player) {
            return;
        }
        
        // 处理不同事件
        try {
            $result = $this->handleEvent($player, $data['event'], $data['data'] ?? []);
            
            // 返回响应
            $server->push($fd, json_encode([
                'event' => $data['event'] . '.response',
                'data' => $result,
            ]));
            
        } catch (\Exception $e) {
            // 返回错误
            $server->push($fd, json_encode([
                'event' => 'error',
                'message' => $e->getMessage(),
            ]));
        }
    }
    
    /**
     * 连接关闭时触发
     */
    public function onClose(Server $server, int $fd, int $reactorId): void
    {
        // 玩家断开连接
        $this->gameSocketService->onPlayerDisconnect($fd);
    }
    
    /**
     * 处理游戏事件
     */
    protected function handleEvent(array $player, string $event, array $data): array
    {
        switch ($event) {
            case 'room.join':
                return $this->gameSocketService->joinRoom($player['id'], $data['room_id']);
                
            case 'room.leave':
                return $this->gameSocketService->leaveRoom($player['id']);
                
            case 'game.action':
                return $this->gameSocketService->handleGameAction($player['id'], $data);
                
            case 'chat.message':
                return $this->gameSocketService->sendChatMessage($player['id'], $data['message']);
                
            case 'heartbeat':
                return ['status' => 'ok', 'timestamp' => time()];
                
            default:
                throw new \Exception('Unknown event: ' . $event);
        }
    }
    
    /**
     * 验证Token
     */
    protected function validateToken(string $token): ?array
    {
        // TODO: 实现JWT验证逻辑
        return null;
    }
}
```

### 1.3 WebSocket 服务层

```php
<?php
namespace App\Service\Game;

use Hyperf\Di\Annotation\Inject;
use Hyperf\Redis\Redis;
use Hyperf\WebSocketServer\Sender;

class GameSocketService
{
    #[Inject]
    protected Redis $redis;
    
    #[Inject]
    protected Sender $sender;
    
    /**
     * 玩家连接
     */
    public function onPlayerConnect(int $fd, array $player): void
    {
        // 保存 FD 映射
        $this->redis->hSet('ws:fd_to_player', $fd, $player['id']);
        $this->redis->hSet('ws:player_to_fd', $player['id'], $fd);
        
        // 更新在线状态
        $this->updatePlayerOnlineStatus($player['id'], true);
    }
    
    /**
     * 玩家断开连接
     */
    public function onPlayerDisconnect(int $fd): void
    {
        // 获取玩家ID
        $playerId = $this->redis->hGet('ws:fd_to_player', $fd);
        
        if (!$playerId) {
            return;
        }
        
        // 清除映射
        $this->redis->hDel('ws:fd_to_player', $fd);
        $this->redis->hDel('ws:player_to_fd', $playerId);
        
        // 更新在线状态
        $this->updatePlayerOnlineStatus($playerId, false);
        
        // 如果在房间中，自动离开
        $roomId = $this->getPlayerRoom($playerId);
        if ($roomId) {
            $this->leaveRoom($playerId);
        }
    }
    
    /**
     * 推送消息给玩家
     */
    public function pushToPlayer(int $playerId, string $event, array $data): bool
    {
        $fd = $this->redis->hGet('ws:player_to_fd', $playerId);
        
        if (!$fd) {
            return false;
        }
        
        $this->sender->push((int)$fd, json_encode([
            'event' => $event,
            'data' => $data,
        ]));
        
        return true;
    }
    
    /**
     * 推送消息给房间所有玩家
     */
    public function pushToRoom(int $roomId, string $event, array $data, ?int $excludePlayerId = null): void
    {
        // 获取房间玩家列表
        $playerIds = $this->redis->sMembers("room:{$roomId}:players");
        
        foreach ($playerIds as $playerId) {
            if ($excludePlayerId && $playerId == $excludePlayerId) {
                continue;
            }
            
            $this->pushToPlayer($playerId, $event, $data);
        }
    }
    
    /**
     * 广播消息给所有在线玩家
     */
    public function broadcast(string $event, array $data): void
    {
        $playerIds = $this->redis->hGetAll('ws:player_to_fd');
        
        foreach ($playerIds as $playerId => $fd) {
            $this->sender->push((int)$fd, json_encode([
                'event' => $event,
                'data' => $data,
            ]));
        }
    }
}
```

---

## 二、排行榜系统

### 2.1 Redis ZSet 实现排行榜

```php
<?php
namespace App\Service\Game;

use Hyperf\Di\Annotation\Inject;
use Hyperf\Redis\Redis;

class RankService
{
    #[Inject]
    protected Redis $redis;
    
    /**
     * 更新玩家分数
     */
    public function updateScore(int $playerId, int $score, string $rankType = 'global'): void
    {
        $key = "rank:{$rankType}";
        
        // 添加或更新分数（ZSet会自动排序）
        $this->redis->zAdd($key, $score, $playerId);
        
        // 设置过期时间（7天）
        $this->redis->expire($key, 7 * 86400);
    }
    
    /**
     * 增加玩家分数
     */
    public function incrementScore(int $playerId, int $increment, string $rankType = 'global'): int
    {
        $key = "rank:{$rankType}";
        
        // 增加分数
        return (int)$this->redis->zIncrBy($key, $increment, $playerId);
    }
    
    /**
     * 获取排行榜（前N名）
     */
    public function getTopRank(int $limit = 100, string $rankType = 'global'): array
    {
        $key = "rank:{$rankType}";
        
        // 获取前N名（倒序，分数从高到低）
        $result = $this->redis->zRevRange($key, 0, $limit - 1, true);
        
        // 格式化数据
        $rank = [];
        $index = 1;
        
        foreach ($result as $playerId => $score) {
            $rank[] = [
                'rank' => $index++,
                'player_id' => $playerId,
                'score' => (int)$score,
            ];
        }
        
        return $rank;
    }
    
    /**
     * 获取玩家排名
     */
    public function getPlayerRank(int $playerId, string $rankType = 'global'): ?array
    {
        $key = "rank:{$rankType}";
        
        // 获取分数
        $score = $this->redis->zScore($key, $playerId);
        
        if ($score === false) {
            return null;
        }
        
        // 获取排名（倒序）
        $rank = $this->redis->zRevRank($key, $playerId);
        
        return [
            'player_id' => $playerId,
            'rank' => $rank + 1, // 排名从1开始
            'score' => (int)$score,
        ];
    }
    
    /**
     * 获取玩家周围排名
     */
    public function getPlayerNearbyRank(int $playerId, int $range = 10, string $rankType = 'global'): array
    {
        $key = "rank:{$rankType}";
        
        // 获取玩家排名
        $rank = $this->redis->zRevRank($key, $playerId);
        
        if ($rank === false) {
            return [];
        }
        
        // 计算范围
        $start = max(0, $rank - $range);
        $end = $rank + $range;
        
        // 获取周围排名
        $result = $this->redis->zRevRange($key, $start, $end, true);
        
        // 格式化数据
        $nearbyRank = [];
        $index = $start + 1;
        
        foreach ($result as $pid => $score) {
            $nearbyRank[] = [
                'rank' => $index++,
                'player_id' => $pid,
                'score' => (int)$score,
                'is_current' => ($pid == $playerId),
            ];
        }
        
        return $nearbyRank;
    }
    
    /**
     * 清除排行榜
     */
    public function clearRank(string $rankType = 'global'): void
    {
        $key = "rank:{$rankType}";
        $this->redis->del($key);
    }
    
    /**
     * 定时任务：保存排行榜到数据库
     */
    public function saveRankToDatabase(string $rankType = 'global'): void
    {
        $rank = $this->getTopRank(10000, $rankType);
        
        // TODO: 批量保存到数据库
        // Db::table('rank_history')->insert($rank);
    }
}
```

### 2.2 多维度排行榜

```php
/**
 * 多维度排行榜
 */
class MultiDimensionRankService
{
    /**
     * 更新玩家多维度排名
     */
    public function updatePlayerRank(int $playerId, array $scores): void
    {
        foreach ($scores as $dimension => $score) {
            $this->redis->zAdd("rank:{$dimension}", $score, $playerId);
        }
    }
    
    /**
     * 获取综合排名
     */
    public function getComprehensiveRank(array $dimensions, array $weights): array
    {
        // 使用 Redis ZUNIONSTORE 计算加权排名
        $keys = array_map(fn($d) => "rank:{$d}", $dimensions);
        $tmpKey = "rank:tmp:" . uniqid();
        
        // 计算加权总分
        $this->redis->zUnionStore($tmpKey, $keys, $weights);
        
        // 获取排行榜
        $result = $this->redis->zRevRange($tmpKey, 0, 99, true);
        
        // 清除临时key
        $this->redis->del($tmpKey);
        
        return $result;
    }
}
```

---

## 三、数据持久化策略

### 3.1 冷热数据分离

```php
<?php
namespace App\Service\Game;

class DataPersistenceService
{
    /**
     * 热数据（Redis）
     * - 玩家在线状态
     * - 房间数据
     * - 游戏状态
     * - 排行榜
     */
    public function saveHotData(string $key, $data, int $ttl = 3600): void
    {
        $this->redis->setex($key, $ttl, json_encode($data));
    }
    
    /**
     * 温数据（Redis + MySQL）
     * - 玩家基本信息
     * - 背包数据
     * - 成就数据
     */
    public function saveWarmData(string $key, array $data): void
    {
        // 1. 写入 Redis 缓存
        $this->redis->setex($key, 3600, json_encode($data));
        
        // 2. 异步写入 MySQL（队列）
        $this->asyncSaveToDatabase($data);
    }
    
    /**
     * 冷数据（MySQL）
     * - 历史战绩
     * - 日志记录
     * - 统计数据
     */
    public function saveColdData(array $data): void
    {
        // 直接写入数据库
        Db::table('battle_history')->insert($data);
    }
    
    /**
     * 异步保存到数据库
     */
    protected function asyncSaveToDatabase(array $data): void
    {
        // 使用队列异步保存
        // $this->queue->push(new SaveToDatabaseJob($data));
    }
}
```

### 3.2 数据同步策略

```php
/**
 * 数据同步策略
 */
class DataSyncStrategy
{
    /**
     * 策略1：定时同步（适用于非关键数据）
     * 每隔N秒同步一次
     */
    public function scheduledSync(): void
    {
        // 使用 Hyperf 定时任务
        // #[Cron(rule: "0/30 * * * * *")] // 每30秒执行
        $this->syncDataToDatabase();
    }
    
    /**
     * 策略2：关键节点同步（适用于重要数据）
     * 游戏结束、离线时同步
     */
    public function criticalPointSync(int $playerId): void
    {
        // 获取玩家所有需要同步的数据
        $data = $this->getPlayerData($playerId);
        
        // 立即写入数据库
        Db::beginTransaction();
        try {
            $this->savePlayerData($playerId, $data);
            Db::commit();
        } catch (\Exception $e) {
            Db::rollBack();
            throw $e;
        }
    }
    
    /**
     * 策略3：增量同步（适用于大量数据）
     * 只同步变化的数据
     */
    public function incrementalSync(int $playerId): void
    {
        // 获取变更数据
        $changes = $this->getPlayerChanges($playerId);
        
        if (empty($changes)) {
            return;
        }
        
        // 批量更新
        foreach ($changes as $table => $data) {
            Db::table($table)->where('player_id', $playerId)->update($data);
        }
        
        // 清除变更标记
        $this->clearPlayerChanges($playerId);
    }
}
```

---

## 四、游戏性能优化

### 4.1 协程并发优化

```php
<?php
use Hyperf\Coroutine\Parallel;

class PerformanceOptimization
{
    /**
     * 批量查询玩家信息（协程并发）
     */
    public function batchGetPlayerInfo(array $playerIds): array
    {
        $parallel = new Parallel(20); // 最多20个并发
        
        foreach ($playerIds as $playerId) {
            $parallel->add(function () use ($playerId) {
                return $this->playerService->getPlayerInfo($playerId);
            });
        }
        
        // 等待所有协程完成
        $results = $parallel->wait();
        
        return $results;
    }
    
    /**
     * 批量查询优化（单次SQL）
     */
    public function batchGetPlayerInfoOptimized(array $playerIds): array
    {
        // 一次性查询所有玩家
        return Db::table('players')
            ->whereIn('id', $playerIds)
            ->get()
            ->keyBy('id')
            ->toArray();
    }
}
```

### 4.2 缓存策略

```php
/**
 * 多级缓存
 */
class MultiLevelCache
{
    /**
     * L1: 进程内存缓存（最快，容量小）
     */
    protected array $localCache = [];
    
    /**
     * L2: Redis 缓存（快，容量大）
     */
    protected Redis $redis;
    
    /**
     * L3: MySQL 数据库（慢，持久化）
     */
    
    /**
     * 获取数据（多级缓存）
     */
    public function get(string $key, callable $loader, int $ttl = 3600)
    {
        // L1: 进程内存
        if (isset($this->localCache[$key])) {
            return $this->localCache[$key];
        }
        
        // L2: Redis
        $value = $this->redis->get($key);
        if ($value !== false) {
            $data = json_decode($value, true);
            $this->localCache[$key] = $data;
            return $data;
        }
        
        // L3: 数据库（通过 loader 加载）
        $data = $loader();
        
        // 写回缓存
        $this->redis->setex($key, $ttl, json_encode($data));
        $this->localCache[$key] = $data;
        
        return $data;
    }
}
```

### 4.3 对象池复用

```php
/**
 * 游戏对象池
 */
class GameObjectPool
{
    protected array $pool = [];
    
    /**
     * 获取对象
     */
    public function acquire(string $class): object
    {
        if (!empty($this->pool[$class])) {
            return array_pop($this->pool[$class]);
        }
        
        return new $class();
    }
    
    /**
     * 归还对象
     */
    public function release(object $object): void
    {
        $class = get_class($object);
        
        // 重置对象状态
        if (method_exists($object, 'reset')) {
            $object->reset();
        }
        
        $this->pool[$class][] = $object;
    }
}
```

---

## 五、游戏数据统计

### 5.1 实时数据统计

```php
<?php
namespace App\Service\Statistics;

class GameStatisticsService
{
    /**
     * 统计在线玩家数
     */
    public function countOnlinePlayers(): int
    {
        return $this->redis->hLen('ws:player_to_fd');
    }
    
    /**
     * 统计游戏中玩家数
     */
    public function countPlayingPlayers(): int
    {
        $rooms = $this->redis->keys('room:data:*');
        $count = 0;
        
        foreach ($rooms as $key) {
            $roomData = $this->redis->hGet($key, 'players');
            if ($roomData) {
                $players = json_decode($roomData, true);
                $count += count($players);
            }
        }
        
        return $count;
    }
    
    /**
     * 统计今日新增玩家
     */
    public function countNewPlayersToday(): int
    {
        $today = date('Y-m-d');
        
        return Db::table('players')
            ->whereDate('created_at', $today)
            ->count();
    }
    
    /**
     * 统计游戏场次
     */
    public function countGamesToday(): array
    {
        $today = date('Y-m-d');
        
        return Db::table('battles')
            ->selectRaw('game_type, COUNT(*) as count')
            ->whereDate('created_at', $today)
            ->groupBy('game_type')
            ->get()
            ->toArray();
    }
    
    /**
     * 实时数据看板
     */
    public function getDashboard(): array
    {
        return [
            'online_players' => $this->countOnlinePlayers(),
            'playing_players' => $this->countPlayingPlayers(),
            'new_players_today' => $this->countNewPlayersToday(),
            'games_today' => $this->countGamesToday(),
            'server_status' => $this->getServerStatus(),
        ];
    }
}
```

### 5.2 玩家行为分析

```php
/**
 * 玩家行为分析
 */
class PlayerBehaviorAnalytics
{
    /**
     * 记录玩家行为
     */
    public function trackEvent(int $playerId, string $event, array $properties = []): void
    {
        $data = [
            'player_id' => $playerId,
            'event' => $event,
            'properties' => json_encode($properties),
            'timestamp' => time(),
            'date' => date('Y-m-d'),
        ];
        
        // 写入日志表
        Db::table('player_events')->insert($data);
        
        // 实时统计（Redis）
        $key = "analytics:event:{$event}:" . date('Ymd');
        $this->redis->incr($key);
        $this->redis->expire($key, 7 * 86400);
    }
    
    /**
     * 玩家留存分析
     */
    public function calculateRetention(string $date): array
    {
        // 新增用户
        $newUsers = Db::table('players')
            ->whereDate('created_at', $date)
            ->pluck('id')
            ->toArray();
        
        // 次日留存
        $nextDay = date('Y-m-d', strtotime($date . ' +1 day'));
        $day1Retention = Db::table('player_events')
            ->whereIn('player_id', $newUsers)
            ->whereDate('date', $nextDay)
            ->distinct('player_id')
            ->count();
        
        // 7日留存
        $day7 = date('Y-m-d', strtotime($date . ' +7 days'));
        $day7Retention = Db::table('player_events')
            ->whereIn('player_id', $newUsers)
            ->whereDate('date', $day7)
            ->distinct('player_id')
            ->count();
        
        return [
            'date' => $date,
            'new_users' => count($newUsers),
            'day1_retention' => $day1Retention,
            'day1_retention_rate' => round($day1Retention / count($newUsers) * 100, 2),
            'day7_retention' => $day7Retention,
            'day7_retention_rate' => round($day7Retention / count($newUsers) * 100, 2),
        ];
    }
}
```

---

## 六、监控与告警

### 6.1 性能监控

```php
/**
 * 性能监控
 */
class PerformanceMonitor
{
    /**
     * 监控API响应时间
     */
    public function trackApiResponse(string $endpoint, float $duration): void
    {
        // 记录到 Redis（时间序列）
        $key = "monitor:api:{$endpoint}:" . date('YmdH');
        
        $this->redis->lPush($key, json_encode([
            'duration' => $duration,
            'timestamp' => microtime(true),
        ]));
        
        // 只保留最近1000条记录
        $this->redis->lTrim($key, 0, 999);
        $this->redis->expire($key, 86400);
        
        // 超过阈值告警
        if ($duration > 1000) { // 超过1秒
            $this->alert('API响应慢', [
                'endpoint' => $endpoint,
                'duration' => $duration,
            ]);
        }
    }
    
    /**
     * 监控内存使用
     */
    public function checkMemoryUsage(): void
    {
        $usage = memory_get_usage(true) / 1024 / 1024; // MB
        
        if ($usage > 512) { // 超过512MB
            $this->alert('内存使用过高', [
                'usage' => $usage . ' MB',
            ]);
        }
    }
    
    /**
     * 发送告警
     */
    protected function alert(string $title, array $data): void
    {
        // 发送到钉钉、企业微信等
        // $this->notificationService->send($title, $data);
    }
}
```

---

## 七、最佳实践总结

### 7.1 开发规范

1. **代码分层**：严格按照 Controller → Service → Dao 分层
2. **业务解耦**：游戏逻辑独立于框架，便于测试和迁移
3. **异常处理**：统一异常处理，记录日志
4. **参数验证**：使用 FormRequest 验证所有输入

### 7.2 性能优化

1. **减少数据库查询**：批量查询、索引优化
2. **合理使用缓存**：多级缓存、缓存预热
3. **协程并发**：充分利用 Hyperf 协程特性
4. **避免循环查询**：N+1 查询问题

### 7.3 安全防护

1. **服务端权威**：关键逻辑必须在服务端验证
2. **输入校验**：所有客户端数据必须验证
3. **防作弊检测**：行为分析、数据校验
4. **限流防护**：API 限流、WebSocket 连接限制

### 7.4 运维监控

1. **日志记录**：完整的操作日志、错误日志
2. **性能监控**：响应时间、并发数、资源使用
3. **告警机制**：异常情况及时告警
4. **数据备份**：定期备份重要数据

---

**文档完成，涵盖了游戏后台开发的所有关键技术点！**
