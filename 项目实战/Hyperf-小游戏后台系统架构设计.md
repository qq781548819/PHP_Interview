# Hyperf 小游戏后台系统架构设计方案

> 基于 Hyperf 协程框架的高性能游戏后台系统完整设计方案

---

## 目录

- [一、游戏后台核心概念](#一游戏后台核心概念)
- [二、系统架构设计](#二系统架构设计)
- [三、通用游戏模块设计](#三通用游戏模块设计)
- [四、各类游戏设计规范](#四各类游戏设计规范)
- [五、关键技术点](#五关键技术点)
- [六、性能优化方案](#六性能优化方案)

---

## 一、游戏后台核心概念

### 1.1 游戏后台特点

#### 与传统业务系统的区别

| 特性 | 传统业务系统 | 游戏后台系统 |
|-----|------------|------------|
| **并发特点** | 峰值并发 | 持续高并发 |
| **实时性** | 秒级响应 | 毫秒级响应 |
| **数据一致性** | 强一致性 | 最终一致性 |
| **状态管理** | 无状态 | 有状态（玩家状态、房间状态） |
| **计算密集度** | IO密集型 | 计算+IO混合型 |

#### 游戏后台核心挑战

1. **高并发**：同时在线用户数可达数万至数百万
2. **低延迟**：操作响应时间要求在 50ms 以内
3. **强实时性**：实时对战、实时排行榜更新
4. **数据安全**：防作弊、防外挂、数据校验
5. **公平性**：随机算法、匹配算法的公平性

### 1.2 游戏分类

#### 按交互方式分类

```
1. 回合制游戏
   - 卡牌游戏（炉石传说、万智牌）
   - 策略游戏（三国杀、狼人杀）
   - 休闲益智（象棋、五子棋）

2. 即时制游戏
   - MOBA游戏（王者荣耀、英雄联盟）
   - FPS游戏（和平精英、CS:GO）
   - 竞速游戏（跑跑卡丁车）

3. 异步游戏
   - 放置类游戏（剑与远征）
   - 养成类游戏（旅行青蛙）
   - 经营类游戏（模拟城市）
```

#### 按游戏规模分类

```
1. 小型游戏（轻量级）
   - 单人益智游戏（消消乐、跳一跳）
   - 简单对战游戏（飞行棋、斗地主）
   - 特点：逻辑简单、状态少、易开发

2. 中型游戏（标准级）
   - 多人在线游戏（狼人杀、剧本杀）
   - 卡牌对战游戏（炉石传说）
   - 特点：逻辑复杂、状态多、需要房间管理

3. 大型游戏（重量级）
   - MMORPG（魔兽世界、剑网三）
   - 大型战术竞技（吃鸡、和平精英）
   - 特点：海量数据、复杂状态同步、需要分布式架构
```

### 1.3 技术选型原因

#### 为什么选择 Hyperf？

1. **协程支持**：天然支持高并发，单机可处理数万并发连接
2. **WebSocket**：内置 WebSocket 支持，适合实时通信
3. **性能优越**：基于 Swoole，性能远超传统 PHP-FPM
4. **生态完善**：丰富的组件库，快速开发
5. **易于扩展**：微服务架构，方便横向扩展

---

## 二、系统架构设计

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         客户端层                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │  H5端    │  │  小程序   │  │  APP端   │  │  PC端     │       │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘       │
└───────┼─────────────┼─────────────┼─────────────┼──────────────┘
        │             │             │             │
        └─────────────┴─────────────┴─────────────┘
                      │
        ┌─────────────┴─────────────┐
        │                           │
        ↓ HTTP/HTTPS                ↓ WebSocket
┌──────────────────┐        ┌──────────────────┐
│   API网关        │        │  WebSocket网关    │
│  (Nginx/Kong)    │        │  (Swoole/Hyperf) │
│  - 负载均衡       │        │  - 长连接管理     │
│  - 限流防护       │        │  - 消息推送       │
│  - SSL终止        │        │  - 心跳检测       │
└────────┬─────────┘        └────────┬─────────┘
         │                           │
         └───────────┬───────────────┘
                     │
                     ↓
┌─────────────────────────────────────────────────────────────────┐
│                    Hyperf 游戏服务集群                            │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                  游戏业务层                               │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐              │  │
│  │  │ 用户服务  │  │ 房间服务  │  │ 匹配服务  │              │  │
│  │  │UserService│  │RoomService│  │MatchSvc │              │  │
│  │  └──────────┘  └──────────┘  └──────────┘              │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐              │  │
│  │  │ 战斗服务  │  │ 道具服务  │  │ 排行服务  │              │  │
│  │  │BattleService│ │ItemService│ │RankService│             │  │
│  │  └──────────┘  └──────────┘  └──────────┘              │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                  核心引擎层                               │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐              │  │
│  │  │游戏状态机 │  │ 回合管理  │  │ 事件系统  │              │  │
│  │  │   FSM    │  │TurnManager│  │EventBus  │              │  │
│  │  └──────────┘  └──────────┘  └──────────┘              │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
        ↓            ↓            ↓
┌──────────┐  ┌──────────┐  ┌──────────┐
│  MySQL   │  │  Redis   │  │  消息队列 │
│  主从分离 │  │  缓存集群 │  │  RabbitMQ│
│  - 玩家数据│  │ - 在线状态│  │ - 异步任务│
│  - 游戏记录│  │ - 房间数据│  │ - 消息通知│
│  - 道具数据│  │ - 排行榜  │  │ - 日志处理│
└──────────┘  └──────────┘  └──────────┘
```

### 2.2 目录结构

```
hyperf-game/
├── app/
│   ├── Controller/
│   │   ├── Game/              # 游戏控制器
│   │   │   ├── RoomController.php          # 房间管理
│   │   │   ├── BattleController.php        # 战斗控制
│   │   │   └── RankController.php          # 排行榜
│   │   ├── WebSocket/         # WebSocket 控制器
│   │   │   ├── GameSocketController.php    # 游戏 WS
│   │   │   └── ChatSocketController.php    # 聊天 WS
│   │   └── Player/            # 玩家控制器
│   │       ├── PlayerController.php        # 玩家信息
│   │       └── ItemController.php          # 道具背包
│   │
│   ├── Service/
│   │   ├── Game/
│   │   │   ├── RoomService.php             # 房间业务逻辑
│   │   │   ├── MatchService.php            # 匹配系统
│   │   │   ├── BattleService.php           # 战斗系统
│   │   │   └── RankService.php             # 排行榜系统
│   │   ├── Player/
│   │   │   ├── PlayerService.php           # 玩家服务
│   │   │   ├── ItemService.php             # 道具服务
│   │   │   └── AchievementService.php      # 成就服务
│   │   └── Core/
│   │       ├── GameEngine.php              # 游戏引擎
│   │       ├── StateManager.php            # 状态管理器
│   │       └── EventBus.php                # 事件总线
│   │
│   ├── GameLogic/             # 游戏逻辑层（独立于框架）
│   │   ├── Card/              # 卡牌游戏逻辑
│   │   │   ├── CardGame.php               # 卡牌游戏基类
│   │   │   ├── Deck.php                   # 牌堆
│   │   │   └── CardEffect.php             # 卡牌效果
│   │   ├── Board/             # 棋盘游戏逻辑
│   │   │   ├── BoardGame.php              # 棋盘游戏基类
│   │   │   ├── Chess.php                  # 国际象棋
│   │   │   └── Gomoku.php                 # 五子棋
│   │   ├── Strategy/          # 策略游戏逻辑
│   │   │   ├── StrategyGame.php           # 策略游戏基类
│   │   │   └── Werewolf.php               # 狼人杀
│   │   └── Common/
│   │       ├── GameInterface.php          # 游戏接口
│   │       ├── RoundManager.php           # 回合管理
│   │       └── ResultCalculator.php       # 结果计算
│   │
│   ├── Model/
│   │   ├── Player.php                      # 玩家模型
│   │   ├── Room.php                        # 房间模型
│   │   ├── Battle.php                      # 战斗记录模型
│   │   ├── Item.php                        # 道具模型
│   │   └── Rank.php                        # 排行榜模型
│   │
│   ├── Dao/
│   │   ├── PlayerDao.php                   # 玩家数据访问
│   │   ├── RoomDao.php                     # 房间数据访问
│   │   ├── BattleDao.php                   # 战斗数据访问
│   │   └── ItemDao.php                     # 道具数据访问
│   │
│   ├── Middleware/
│   │   ├── GameAuthMiddleware.php          # 游戏认证
│   │   ├── AntiCheatMiddleware.php         # 防作弊
│   │   └── RateLimitMiddleware.php         # 限流控制
│   │
│   ├── Constants/
│   │   ├── GameStatus.php                  # 游戏状态常量
│   │   ├── RoomStatus.php                  # 房间状态常量
│   │   ├── ItemType.php                    # 道具类型常量
│   │   └── ErrorCode.php                   # 错误码常量
│   │
│   ├── Listener/
│   │   ├── GameEventListener.php           # 游戏事件监听
│   │   ├── BattleEventListener.php         # 战斗事件监听
│   │   └── RankUpdateListener.php          # 排行榜更新监听
│   │
│   └── Task/
│       ├── RoomCleanTask.php               # 房间清理任务
│       ├── RankUpdateTask.php              # 排行榜更新任务
│       └── DataStatisticsTask.php          # 数据统计任务
│
├── config/
│   ├── autoload/
│   │   ├── game.php                        # 游戏配置
│   │   ├── websocket.php                   # WebSocket 配置
│   │   └── redis.php                       # Redis 配置
│   └── routes.php
│
├── storage/
│   ├── game_data/                          # 游戏数据
│   │   ├── cards/                          # 卡牌数据
│   │   ├── levels/                         # 关卡数据
│   │   └── configs/                        # 游戏配置
│   └── logs/
│       ├── game/                           # 游戏日志
│       ├── battle/                         # 战斗日志
│       └── cheat/                          # 作弊检测日志
│
└── test/
    ├── Unit/                               # 单元测试
    │   ├── GameLogic/                      # 游戏逻辑测试
    │   └── Service/                        # 服务层测试
    └── Feature/                            # 功能测试
        └── Game/                           # 游戏功能测试
```

### 2.3 数据流向

```
┌──────────────────────────────────────────────────────────────┐
│  1. 玩家操作流程                                              │
│                                                               │
│  客户端 → WebSocket → Controller → Service → GameLogic       │
│                                       ↓                       │
│                                    更新状态                    │
│                                       ↓                       │
│  客户端 ← WebSocket ← Broadcast ← EventBus                   │
└──────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│  2. 数据持久化流程                                            │
│                                                               │
│  GameLogic → Service → Dao → MySQL/Redis                     │
│      ↓                                                        │
│  EventBus → Listener → 异步任务 → 数据统计/排行榜更新         │
└──────────────────────────────────────────────────────────────┘
```

---

## 三、通用游戏模块设计

### 3.1 玩家系统

#### 数据库设计

```sql
-- 玩家表
CREATE TABLE `players` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT '玩家ID',
  `user_id` BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `nickname` VARCHAR(50) NOT NULL COMMENT '昵称',
  `avatar` VARCHAR(255) DEFAULT NULL COMMENT '头像',
  `level` INT NOT NULL DEFAULT 1 COMMENT '等级',
  `exp` BIGINT NOT NULL DEFAULT 0 COMMENT '经验值',
  `coins` BIGINT NOT NULL DEFAULT 0 COMMENT '金币',
  `diamonds` BIGINT NOT NULL DEFAULT 0 COMMENT '钻石',
  `win_count` INT NOT NULL DEFAULT 0 COMMENT '胜利次数',
  `lose_count` INT NOT NULL DEFAULT 0 COMMENT '失败次数',
  `total_games` INT NOT NULL DEFAULT 0 COMMENT '总游戏次数',
  `win_rate` DECIMAL(5,2) NOT NULL DEFAULT 0.00 COMMENT '胜率',
  `rank_score` INT NOT NULL DEFAULT 1000 COMMENT '排位分数',
  `vip_level` TINYINT NOT NULL DEFAULT 0 COMMENT 'VIP等级',
  `is_banned` TINYINT NOT NULL DEFAULT 0 COMMENT '是否封禁：0-否 1-是',
  `banned_until` DATETIME DEFAULT NULL COMMENT '封禁截止时间',
  `last_login_at` DATETIME DEFAULT NULL COMMENT '最后登录时间',
  `last_login_ip` VARCHAR(50) DEFAULT NULL COMMENT '最后登录IP',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_id` (`user_id`),
  KEY `idx_level` (`level`),
  KEY `idx_rank_score` (`rank_score`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='玩家表';

-- 玩家在线状态（存储在 Redis）
Key: player:online:{player_id}
Value: {
  "player_id": 1001,
  "nickname": "Player1",
  "status": 1,  // 0-离线 1-在线 2-游戏中
  "room_id": null,
  "last_heartbeat": 1704096000
}
TTL: 300 秒
```

#### PlayerService.php

```php
<?php
namespace App\Service\Player;

use Hyperf\Di\Annotation\Inject;
use Hyperf\Redis\Redis;
use App\Dao\PlayerDao;
use App\Constants\PlayerStatus;

class PlayerService
{
    #[Inject]
    protected PlayerDao $playerDao;
    
    #[Inject]
    protected Redis $redis;
    
    /**
     * 获取玩家信息
     */
    public function getPlayerInfo(int $playerId): ?array
    {
        // 优先从缓存获取
        $cacheKey = "player:info:{$playerId}";
        $playerInfo = $this->redis->get($cacheKey);
        
        if ($playerInfo) {
            return json_decode($playerInfo, true);
        }
        
        // 从数据库获取
        $player = $this->playerDao->findById($playerId);
        
        if ($player) {
            // 写入缓存（1小时）
            $this->redis->setex($cacheKey, 3600, json_encode($player));
        }
        
        return $player;
    }
    
    /**
     * 更新玩家在线状态
     */
    public function updateOnlineStatus(int $playerId, int $status): void
    {
        $key = "player:online:{$playerId}";
        
        $data = [
            'player_id' => $playerId,
            'status' => $status,
            'last_heartbeat' => time(),
        ];
        
        // 设置在线状态，5分钟过期
        $this->redis->setex($key, 300, json_encode($data));
    }
    
    /**
     * 检查玩家是否在线
     */
    public function isOnline(int $playerId): bool
    {
        $key = "player:online:{$playerId}";
        return $this->redis->exists($key);
    }
    
    /**
     * 更新玩家战绩
     */
    public function updateBattleRecord(int $playerId, bool $isWin): void
    {
        $player = $this->playerDao->findById($playerId);
        
        if (!$player) {
            return;
        }
        
        $updateData = [
            'total_games' => $player['total_games'] + 1,
        ];
        
        if ($isWin) {
            $updateData['win_count'] = $player['win_count'] + 1;
            $updateData['exp'] = $player['exp'] + 100; // 胜利获得100经验
            $updateData['coins'] = $player['coins'] + 50; // 胜利获得50金币
        } else {
            $updateData['lose_count'] = $player['lose_count'] + 1;
            $updateData['exp'] = $player['exp'] + 30; // 失败获得30经验
        }
        
        // 计算胜率
        $updateData['win_rate'] = round(
            ($updateData['win_count'] ?? $player['win_count']) / $updateData['total_games'] * 100,
            2
        );
        
        // 更新数据库
        $this->playerDao->update($playerId, $updateData);
        
        // 清除缓存
        $this->redis->del("player:info:{$playerId}");
        
        // 检查是否升级
        $this->checkLevelUp($playerId, $updateData['exp']);
    }
    
    /**
     * 检查升级
     */
    private function checkLevelUp(int $playerId, int $exp): void
    {
        $player = $this->playerDao->findById($playerId);
        $currentLevel = $player['level'];
        
        // 升级经验计算：level * 1000
        $requiredExp = $currentLevel * 1000;
        
        if ($exp >= $requiredExp) {
            // 升级
            $this->playerDao->update($playerId, [
                'level' => $currentLevel + 1,
                'exp' => $exp - $requiredExp,
            ]);
            
            // 触发升级事件
            // Event::dispatch(new PlayerLevelUpEvent($playerId, $currentLevel + 1));
        }
    }
}
```

### 3.2 房间系统

#### 房间状态机

```
                    ┌─────────────┐
                    │   WAITING   │ (等待中)
                    │  等待玩家加入 │
                    └──────┬──────┘
                           │ 人数满 / 房主开始
                           ↓
                    ┌─────────────┐
                    │   READY     │ (准备中)
                    │  玩家准备确认 │
                    └──────┬──────┘
                           │ 全部准备
                           ↓
                    ┌─────────────┐
                    │   PLAYING   │ (游戏中)
                    │  游戏进行中   │
                    └──────┬──────┘
                           │ 游戏结束
                           ↓
                    ┌─────────────┐
                    │  FINISHED   │ (已结束)
                    │  结算奖励    │
                    └──────┬──────┘
                           │ 自动清理
                           ↓
                    ┌─────────────┐
                    │   CLOSED    │ (已关闭)
                    └─────────────┘
```

#### 数据库设计

```sql
-- 房间表
CREATE TABLE `rooms` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT '房间ID',
  `room_no` VARCHAR(20) NOT NULL COMMENT '房间号',
  `game_type` VARCHAR(50) NOT NULL COMMENT '游戏类型',
  `game_mode` VARCHAR(50) DEFAULT NULL COMMENT '游戏模式',
  `owner_id` BIGINT UNSIGNED NOT NULL COMMENT '房主ID',
  `max_players` TINYINT NOT NULL DEFAULT 4 COMMENT '最大人数',
  `current_players` TINYINT NOT NULL DEFAULT 0 COMMENT '当前人数',
  `status` TINYINT NOT NULL DEFAULT 0 COMMENT '状态：0-等待 1-准备 2-游戏中 3-已结束 4-已关闭',
  `is_private` TINYINT NOT NULL DEFAULT 0 COMMENT '是否私有：0-公开 1-私有',
  `password` VARCHAR(50) DEFAULT NULL COMMENT '房间密码',
  `settings` JSON DEFAULT NULL COMMENT '房间设置',
  `started_at` DATETIME DEFAULT NULL COMMENT '开始时间',
  `finished_at` DATETIME DEFAULT NULL COMMENT '结束时间',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_room_no` (`room_no`),
  KEY `idx_game_type` (`game_type`),
  KEY `idx_status` (`status`),
  KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='房间表';

-- 房间玩家关联表
CREATE TABLE `room_players` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT,
  `room_id` BIGINT UNSIGNED NOT NULL COMMENT '房间ID',
  `player_id` BIGINT UNSIGNED NOT NULL COMMENT '玩家ID',
  `seat_index` TINYINT NOT NULL COMMENT '座位编号',
  `is_ready` TINYINT NOT NULL DEFAULT 0 COMMENT '是否准备：0-未准备 1-已准备',
  `join_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '加入时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_room_player` (`room_id`, `player_id`),
  KEY `idx_room_id` (`room_id`),
  KEY `idx_player_id` (`player_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='房间玩家表';

-- 房间实时数据（存储在 Redis Hash）
Key: room:data:{room_id}
Hash Fields:
  - room_no: 房间号
  - status: 当前状态
  - players: 玩家列表（JSON）
  - game_state: 游戏状态（JSON）
  - created_at: 创建时间
TTL: 24小时
```

#### RoomService.php（核心方法）

```php
<?php
namespace App\Service\Game;

use Hyperf\Di\Annotation\Inject;
use Hyperf\Redis\Redis;
use Hyperf\DbConnection\Db;
use App\Dao\RoomDao;
use App\Constants\RoomStatus;
use App\Exception\GameException;

class RoomService
{
    #[Inject]
    protected RoomDao $roomDao;
    
    #[Inject]
    protected Redis $redis;
    
    /**
     * 创建房间
     */
    public function createRoom(int $ownerId, string $gameType, array $settings): array
    {
        // 生成房间号（6位数字）
        $roomNo = $this->generateRoomNo();
        
        // 事务处理
        Db::beginTransaction();
        try {
            // 1. 创建房间记录
            $roomData = [
                'room_no' => $roomNo,
                'game_type' => $gameType,
                'game_mode' => $settings['mode'] ?? 'normal',
                'owner_id' => $ownerId,
                'max_players' => $settings['max_players'] ?? 4,
                'current_players' => 1,
                'status' => RoomStatus::WAITING,
                'is_private' => $settings['is_private'] ?? 0,
                'password' => $settings['password'] ?? null,
                'settings' => json_encode($settings),
            ];
            
            $roomId = $this->roomDao->insert($roomData);
            
            // 2. 房主加入房间
            $this->addPlayerToRoom($roomId, $ownerId, 0);
            
            // 3. 初始化房间缓存
            $this->initRoomCache($roomId, $roomData);
            
            Db::commit();
            
            return array_merge($roomData, ['id' => $roomId]);
            
        } catch (\Exception $e) {
            Db::rollBack();
            throw new GameException('Failed to create room: ' . $e->getMessage());
        }
    }
    
    /**
     * 加入房间
     */
    public function joinRoom(int $playerId, string $roomNo, ?string $password = null): array
    {
        // 1. 查找房间
        $room = $this->roomDao->findByRoomNo($roomNo);
        
        if (!$room) {
            throw new GameException('Room not found');
        }
        
        // 2. 检查房间状态
        if ($room['status'] != RoomStatus::WAITING) {
            throw new GameException('Room is not available');
        }
        
        // 3. 检查人数限制
        if ($room['current_players'] >= $room['max_players']) {
            throw new GameException('Room is full');
        }
        
        // 4. 检查密码
        if ($room['is_private'] && $room['password'] !== $password) {
            throw new GameException('Invalid password');
        }
        
        // 5. 添加玩家到房间
        $seatIndex = $room['current_players'];
        $this->addPlayerToRoom($room['id'], $playerId, $seatIndex);
        
        // 6. 更新房间人数
        $this->roomDao->update($room['id'], [
            'current_players' => $room['current_players'] + 1
        ]);
        
        // 7. 更新缓存
        $this->updateRoomCache($room['id']);
        
        // 8. 广播玩家加入事件
        $this->broadcastToRoom($room['id'], 'player.joined', [
            'player_id' => $playerId,
            'seat_index' => $seatIndex,
        ]);
        
        return $this->getRoomInfo($room['id']);
    }
    
    /**
     * 离开房间
     */
    public function leaveRoom(int $playerId, int $roomId): void
    {
        $room = $this->roomDao->findById($roomId);
        
        if (!$room) {
            return;
        }
        
        Db::beginTransaction();
        try {
            // 1. 移除玩家
            Db::table('room_players')
                ->where('room_id', $roomId)
                ->where('player_id', $playerId)
                ->delete();
            
            // 2. 更新房间人数
            $currentPlayers = $room['current_players'] - 1;
            
            if ($currentPlayers <= 0) {
                // 房间无人，关闭房间
                $this->closeRoom($roomId);
            } else {
                // 更新人数
                $this->roomDao->update($roomId, [
                    'current_players' => $currentPlayers
                ]);
                
                // 如果离开的是房主，转移房主权限
                if ($room['owner_id'] == $playerId) {
                    $newOwner = Db::table('room_players')
                        ->where('room_id', $roomId)
                        ->orderBy('id', 'asc')
                        ->first();
                    
                    if ($newOwner) {
                        $this->roomDao->update($roomId, [
                            'owner_id' => $newOwner->player_id
                        ]);
                    }
                }
            }
            
            Db::commit();
            
            // 3. 广播玩家离开事件
            $this->broadcastToRoom($roomId, 'player.left', [
                'player_id' => $playerId,
            ]);
            
        } catch (\Exception $e) {
            Db::rollBack();
            throw $e;
        }
    }
    
    /**
     * 开始游戏
     */
    public function startGame(int $roomId, int $playerId): void
    {
        $room = $this->roomDao->findById($roomId);
        
        // 验证权限（只有房主可以开始）
        if ($room['owner_id'] != $playerId) {
            throw new GameException('Only room owner can start the game');
        }
        
        // 检查人数
        if ($room['current_players'] < 2) {
            throw new GameException('Not enough players');
        }
        
        // 检查所有玩家是否准备
        $notReadyCount = Db::table('room_players')
            ->where('room_id', $roomId)
            ->where('is_ready', 0)
            ->where('player_id', '!=', $playerId) // 房主不需要准备
            ->count();
        
        if ($notReadyCount > 0) {
            throw new GameException('Not all players are ready');
        }
        
        // 更新房间状态
        $this->roomDao->update($roomId, [
            'status' => RoomStatus::PLAYING,
            'started_at' => date('Y-m-d H:i:s'),
        ]);
        
        // 初始化游戏状态
        $this->initGameState($roomId);
        
        // 广播游戏开始事件
        $this->broadcastToRoom($roomId, 'game.started', [
            'room_id' => $roomId,
            'started_at' => time(),
        ]);
    }
    
    /**
     * 生成房间号
     */
    private function generateRoomNo(): string
    {
        do {
            $roomNo = str_pad(mt_rand(1, 999999), 6, '0', STR_PAD_LEFT);
            $exists = $this->roomDao->existsByRoomNo($roomNo);
        } while ($exists);
        
        return $roomNo;
    }
    
    /**
     * 向房间广播消息
     */
    private function broadcastToRoom(int $roomId, string $event, array $data): void
    {
        // 获取房间内所有玩家
        $players = Db::table('room_players')
            ->where('room_id', $roomId)
            ->pluck('player_id')
            ->toArray();
        
        // 推送消息（通过 WebSocket）
        foreach ($players as $playerId) {
            $this->pushToPlayer($playerId, $event, $data);
        }
    }
    
    /**
     * 推送消息给玩家（通过 WebSocket）
     */
    private function pushToPlayer(int $playerId, string $event, array $data): void
    {
        // TODO: 实现 WebSocket 推送逻辑
        // $this->websocketService->push($playerId, $event, $data);
    }
}
```

### 3.3 匹配系统

#### 匹配算法

```php
<?php
namespace App\Service\Game;

use Hyperf\Di\Annotation\Inject;
use Hyperf\Redis\Redis;

class MatchService
{
    #[Inject]
    protected Redis $redis;
    
    /**
     * 加入匹配队列
     */
    public function joinMatchQueue(int $playerId, string $gameType): void
    {
        $queueKey = "match:queue:{$gameType}";
        
        // 玩家信息
        $playerData = [
            'player_id' => $playerId,
            'rank_score' => $this->getPlayerRankScore($playerId),
            'join_time' => time(),
        ];
        
        // 加入有序集合（按时间排序）
        $this->redis->zAdd($queueKey, time(), json_encode($playerData));
        
        // 设置玩家匹配状态
        $this->redis->setex("match:player:{$playerId}", 300, $gameType);
        
        // 尝试匹配
        $this->tryMatch($gameType);
    }
    
    /**
     * 尝试匹配
     */
    private function tryMatch(string $gameType): void
    {
        $queueKey = "match:queue:{$gameType}";
        
        // 获取队列中的玩家（最多20个）
        $players = $this->redis->zRange($queueKey, 0, 19, true);
        
        if (count($players) < 2) {
            return; // 人数不足
        }
        
        // 解析玩家数据
        $playerList = [];
        foreach ($players as $playerJson => $score) {
            $playerList[] = json_decode($playerJson, true);
        }
        
        // 匹配算法：根据分数和等待时间匹配
        $matches = $this->matchPlayers($playerList, 2); // 2v2
        
        foreach ($matches as $match) {
            // 创建房间
            $this->createMatchRoom($gameType, $match);
            
            // 从队列中移除已匹配的玩家
            foreach ($match as $player) {
                $this->redis->zRem($queueKey, json_encode($player));
                $this->redis->del("match:player:{$player['player_id']}");
            }
        }
    }
    
    /**
     * 匹配算法（简化版）
     */
    private function matchPlayers(array $players, int $teamSize): array
    {
        $matches = [];
        $matchGroup = [];
        
        foreach ($players as $player) {
            $matchGroup[] = $player;
            
            if (count($matchGroup) >= $teamSize) {
                $matches[] = $matchGroup;
                $matchGroup = [];
            }
        }
        
        return $matches;
    }
}
```

继续下一部分...


