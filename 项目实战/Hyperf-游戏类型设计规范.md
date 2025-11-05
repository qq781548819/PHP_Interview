# Hyperf 各类游戏设计规范与实现

> 不同类型游戏的设计规范、核心逻辑和最佳实践

---

## 一、卡牌游戏设计

### 1.1 核心概念

#### 卡牌游戏特点
- **牌堆管理**：抽牌、弃牌、洗牌
- **回合制**：按顺序出牌
- **卡牌效果**：攻击、防御、技能
- **资源系统**：费用、法力值

### 1.2 数据库设计

```sql
-- 卡牌配置表（静态数据）
CREATE TABLE `card_configs` (
  `id` INT UNSIGNED AUTO_INCREMENT,
  `card_code` VARCHAR(50) NOT NULL COMMENT '卡牌编码',
  `card_name` VARCHAR(100) NOT NULL COMMENT '卡牌名称',
  `card_type` TINYINT NOT NULL COMMENT '卡牌类型：1-随从 2-法术 3-武器 4-英雄',
  `cost` TINYINT NOT NULL COMMENT '费用',
  `attack` INT DEFAULT NULL COMMENT '攻击力',
  `health` INT DEFAULT NULL COMMENT '生命值',
  `rarity` TINYINT NOT NULL COMMENT '稀有度：1-普通 2-稀有 3-史诗 4-传说',
  `effects` JSON DEFAULT NULL COMMENT '卡牌效果',
  `description` TEXT COMMENT '描述',
  `image_url` VARCHAR(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_card_code` (`card_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='卡牌配置表';

-- 玩家卡组表
CREATE TABLE `player_decks` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT,
  `player_id` BIGINT UNSIGNED NOT NULL,
  `deck_name` VARCHAR(50) NOT NULL COMMENT '卡组名称',
  `deck_code` VARCHAR(100) NOT NULL COMMENT '卡组编码',
  `cards` JSON NOT NULL COMMENT '卡牌列表 [{"card_code":"xxx", "count":2}]',
  `hero_class` VARCHAR(50) NOT NULL COMMENT '英雄职业',
  `is_default` TINYINT NOT NULL DEFAULT 0 COMMENT '是否默认卡组',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_player_id` (`player_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='玩家卡组表';

-- 对战记录表
CREATE TABLE `card_battles` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT,
  `room_id` BIGINT UNSIGNED NOT NULL,
  `player1_id` BIGINT UNSIGNED NOT NULL,
  `player2_id` BIGINT UNSIGNED NOT NULL,
  `winner_id` BIGINT UNSIGNED DEFAULT NULL,
  `player1_deck` VARCHAR(100) NOT NULL COMMENT '玩家1卡组编码',
  `player2_deck` VARCHAR(100) NOT NULL COMMENT '玩家2卡组编码',
  `total_rounds` INT NOT NULL DEFAULT 0 COMMENT '总回合数',
  `battle_log` LONGTEXT COMMENT '战斗日志（JSON）',
  `started_at` DATETIME NOT NULL,
  `finished_at` DATETIME DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_room_id` (`room_id`),
  KEY `idx_player1` (`player1_id`),
  KEY `idx_player2` (`player2_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='卡牌对战记录表';
```

### 1.3 卡牌游戏核心逻辑

#### CardGame.php（基类）

```php
<?php
namespace App\GameLogic\Card;

class CardGame
{
    protected array $players = [];
    protected array $decks = [];
    protected array $hands = [];
    protected array $boards = [];
    protected int $currentPlayer = 0;
    protected int $currentRound = 0;
    protected int $maxMana = 0;
    
    /**
     * 初始化游戏
     */
    public function initialize(array $players, array $decks): void
    {
        $this->players = $players;
        $this->decks = $decks;
        $this->currentRound = 1;
        
        // 初始化每个玩家
        foreach ($players as $index => $player) {
            // 洗牌
            $this->shuffleDeck($index);
            
            // 初始手牌（先手3张，后手4张）
            $initialCards = $index == 0 ? 3 : 4;
            $this->drawCards($index, $initialCards);
            
            // 初始化法力值
            $this->players[$index]['mana'] = 0;
            $this->players[$index]['max_mana'] = 0;
            $this->players[$index]['health'] = 30;
            
            // 初始化战场
            $this->boards[$index] = [];
        }
    }
    
    /**
     * 洗牌
     */
    protected function shuffleDeck(int $playerIndex): void
    {
        $deck = $this->decks[$playerIndex];
        shuffle($deck);
        $this->decks[$playerIndex] = $deck;
    }
    
    /**
     * 抽牌
     */
    protected function drawCards(int $playerIndex, int $count): array
    {
        $drawnCards = [];
        
        for ($i = 0; $i < $count; $i++) {
            $card = $this->drawCard($playerIndex);
            if ($card) {
                $drawnCards[] = $card;
            }
        }
        
        return $drawnCards;
    }
    
    /**
     * 抽一张牌
     */
    protected function drawCard(int $playerIndex): ?array
    {
        // 检查牌堆是否为空
        if (empty($this->decks[$playerIndex])) {
            // 疲劳伤害
            $this->dealFatigueDamage($playerIndex);
            return null;
        }
        
        // 从牌堆抽牌
        $card = array_shift($this->decks[$playerIndex]);
        
        // 检查手牌上限（10张）
        if (count($this->hands[$playerIndex] ?? []) >= 10) {
            // 手牌已满，牌被烧毁
            return null;
        }
        
        // 添加到手牌
        $this->hands[$playerIndex][] = $card;
        
        return $card;
    }
    
    /**
     * 疲劳伤害
     */
    protected function dealFatigueDamage(int $playerIndex): void
    {
        $fatigueCount = ($this->players[$playerIndex]['fatigue'] ?? 0) + 1;
        $this->players[$playerIndex]['fatigue'] = $fatigueCount;
        
        // 造成疲劳伤害
        $this->dealDamage($playerIndex, $fatigueCount);
    }
    
    /**
     * 回合开始
     */
    public function startTurn(): array
    {
        $playerIndex = $this->currentPlayer;
        
        // 增加回合数
        $this->currentRound++;
        
        // 恢复法力值（最多10点）
        $this->maxMana = min($this->currentRound, 10);
        $this->players[$playerIndex]['max_mana'] = $this->maxMana;
        $this->players[$playerIndex]['mana'] = $this->maxMana;
        
        // 抽一张牌
        $drawnCard = $this->drawCard($playerIndex);
        
        // 刷新随从攻击次数
        foreach ($this->boards[$playerIndex] as &$minion) {
            $minion['can_attack'] = true;
            $minion['summoning_sick'] = false;
        }
        
        return [
            'player' => $playerIndex,
            'round' => $this->currentRound,
            'mana' => $this->players[$playerIndex]['mana'],
            'drawn_card' => $drawnCard,
        ];
    }
    
    /**
     * 打出卡牌
     */
    public function playCard(int $playerIndex, int $cardIndex, array $targets = []): array
    {
        // 验证是否是当前玩家
        if ($playerIndex != $this->currentPlayer) {
            throw new \Exception('Not your turn');
        }
        
        // 获取卡牌
        $card = $this->hands[$playerIndex][$cardIndex] ?? null;
        
        if (!$card) {
            throw new \Exception('Card not found');
        }
        
        // 检查法力值
        if ($card['cost'] > $this->players[$playerIndex]['mana']) {
            throw new \Exception('Not enough mana');
        }
        
        // 扣除法力值
        $this->players[$playerIndex]['mana'] -= $card['cost'];
        
        // 从手牌移除
        array_splice($this->hands[$playerIndex], $cardIndex, 1);
        
        // 执行卡牌效果
        $result = $this->executeCardEffect($playerIndex, $card, $targets);
        
        return $result;
    }
    
    /**
     * 执行卡牌效果
     */
    protected function executeCardEffect(int $playerIndex, array $card, array $targets): array
    {
        $result = [
            'card' => $card,
            'effects' => [],
        ];
        
        switch ($card['card_type']) {
            case 1: // 随从
                // 召唤随从
                $minion = [
                    'card_code' => $card['card_code'],
                    'attack' => $card['attack'],
                    'health' => $card['health'],
                    'can_attack' => false,
                    'summoning_sick' => true,
                ];
                
                $this->boards[$playerIndex][] = $minion;
                $result['effects'][] = ['type' => 'summon', 'minion' => $minion];
                break;
                
            case 2: // 法术
                // 执行法术效果
                $result['effects'] = $this->executeSpellEffect($card, $targets);
                break;
                
            case 3: // 武器
                // 装备武器
                $this->players[$playerIndex]['weapon'] = [
                    'attack' => $card['attack'],
                    'durability' => $card['health'],
                ];
                $result['effects'][] = ['type' => 'equip_weapon'];
                break;
        }
        
        return $result;
    }
    
    /**
     * 随从攻击
     */
    public function minionAttack(int $playerIndex, int $minionIndex, string $targetType, int $targetIndex): array
    {
        $minion = $this->boards[$playerIndex][$minionIndex] ?? null;
        
        if (!$minion) {
            throw new \Exception('Minion not found');
        }
        
        // 检查是否可以攻击
        if (!$minion['can_attack'] || $minion['summoning_sick']) {
            throw new \Exception('Minion cannot attack');
        }
        
        $opponentIndex = 1 - $playerIndex;
        
        if ($targetType == 'hero') {
            // 攻击英雄
            $this->dealDamage($opponentIndex, $minion['attack']);
            
            return [
                'type' => 'attack_hero',
                'damage' => $minion['attack'],
                'opponent_health' => $this->players[$opponentIndex]['health'],
            ];
        } else {
            // 攻击随从
            $targetMinion = $this->boards[$opponentIndex][$targetIndex] ?? null;
            
            if (!$targetMinion) {
                throw new \Exception('Target minion not found');
            }
            
            // 互相造成伤害
            $minion['health'] -= $targetMinion['attack'];
            $targetMinion['health'] -= $minion['attack'];
            
            $result = [
                'type' => 'attack_minion',
                'attacker_health' => $minion['health'],
                'target_health' => $targetMinion['health'],
            ];
            
            // 检查死亡
            if ($minion['health'] <= 0) {
                array_splice($this->boards[$playerIndex], $minionIndex, 1);
                $result['attacker_died'] = true;
            }
            
            if ($targetMinion['health'] <= 0) {
                array_splice($this->boards[$opponentIndex], $targetIndex, 1);
                $result['target_died'] = true;
            }
            
            return $result;
        }
    }
    
    /**
     * 造成伤害
     */
    protected function dealDamage(int $playerIndex, int $damage): void
    {
        $this->players[$playerIndex]['health'] -= $damage;
    }
    
    /**
     * 结束回合
     */
    public function endTurn(): void
    {
        // 切换玩家
        $this->currentPlayer = 1 - $this->currentPlayer;
    }
    
    /**
     * 检查游戏是否结束
     */
    public function isGameOver(): ?array
    {
        foreach ($this->players as $index => $player) {
            if ($player['health'] <= 0) {
                return [
                    'winner' => 1 - $index,
                    'loser' => $index,
                    'reason' => 'health_zero',
                ];
            }
        }
        
        return null;
    }
    
    /**
     * 获取游戏状态
     */
    public function getGameState(): array
    {
        return [
            'round' => $this->currentRound,
            'current_player' => $this->currentPlayer,
            'players' => $this->players,
            'hands' => $this->hands,
            'boards' => $this->boards,
            'deck_counts' => [
                count($this->decks[0]),
                count($this->decks[1]),
            ],
        ];
    }
}
```

---

## 二、棋盘游戏设计

### 2.1 核心概念

#### 棋盘游戏特点
- **棋盘表示**：二维数组或一维数组
- **移动规则**：合法性校验
- **胜负判定**：连珠、将军、占领等
- **悔棋撤销**：历史记录

### 2.2 五子棋实现

```php
<?php
namespace App\GameLogic\Board;

class Gomoku
{
    const BOARD_SIZE = 15;
    const EMPTY = 0;
    const BLACK = 1;
    const WHITE = 2;
    
    protected array $board = [];
    protected int $currentPlayer = self::BLACK;
    protected array $history = [];
    
    /**
     * 初始化棋盘
     */
    public function initialize(): void
    {
        $this->board = array_fill(0, self::BOARD_SIZE, array_fill(0, self::BOARD_SIZE, self::EMPTY));
        $this->currentPlayer = self::BLACK;
        $this->history = [];
    }
    
    /**
     * 下棋
     */
    public function makeMove(int $x, int $y): array
    {
        // 验证坐标
        if (!$this->isValidPosition($x, $y)) {
            throw new \Exception('Invalid position');
        }
        
        // 检查位置是否为空
        if ($this->board[$x][$y] != self::EMPTY) {
            throw new \Exception('Position already occupied');
        }
        
        // 落子
        $this->board[$x][$y] = $this->currentPlayer;
        
        // 记录历史
        $this->history[] = [
            'x' => $x,
            'y' => $y,
            'player' => $this->currentPlayer,
        ];
        
        // 检查胜负
        $winner = $this->checkWinner($x, $y);
        
        $result = [
            'x' => $x,
            'y' => $y,
            'player' => $this->currentPlayer,
            'winner' => $winner,
        ];
        
        // 切换玩家
        if (!$winner) {
            $this->currentPlayer = $this->currentPlayer == self::BLACK ? self::WHITE : self::BLACK;
        }
        
        return $result;
    }
    
    /**
     * 验证坐标
     */
    protected function isValidPosition(int $x, int $y): bool
    {
        return $x >= 0 && $x < self::BOARD_SIZE && $y >= 0 && $y < self::BOARD_SIZE;
    }
    
    /**
     * 检查胜负
     */
    protected function checkWinner(int $x, int $y): ?int
    {
        $player = $this->board[$x][$y];
        
        // 检查四个方向
        $directions = [
            [[0, 1], [0, -1]],    // 水平
            [[1, 0], [-1, 0]],    // 垂直
            [[1, 1], [-1, -1]],   // 主对角线
            [[1, -1], [-1, 1]],   // 副对角线
        ];
        
        foreach ($directions as $direction) {
            $count = 1; // 当前棋子
            
            // 两个方向
            foreach ($direction as [$dx, $dy]) {
                $nx = $x + $dx;
                $ny = $y + $dy;
                
                while ($this->isValidPosition($nx, $ny) && $this->board[$nx][$ny] == $player) {
                    $count++;
                    $nx += $dx;
                    $ny += $dy;
                }
            }
            
            // 五子连珠
            if ($count >= 5) {
                return $player;
            }
        }
        
        return null;
    }
    
    /**
     * 悔棋
     */
    public function undo(): ?array
    {
        if (empty($this->history)) {
            return null;
        }
        
        $lastMove = array_pop($this->history);
        
        // 清空该位置
        $this->board[$lastMove['x']][$lastMove['y']] = self::EMPTY;
        
        // 切换回上一个玩家
        $this->currentPlayer = $lastMove['player'];
        
        return $lastMove;
    }
    
    /**
     * 获取棋盘状态
     */
    public function getBoardState(): array
    {
        return [
            'board' => $this->board,
            'current_player' => $this->currentPlayer,
            'move_count' => count($this->history),
        ];
    }
}
```

---

## 三、策略游戏设计

### 3.1 狼人杀游戏

#### 核心概念
- **角色分配**：狼人、村民、预言家、女巫、猎人
- **阶段流转**：天黑请闭眼 → 狼人杀人 → 预言家验人 → 天亮请睁眼 → 投票
- **技能系统**：预言家验人、女巫解药/毒药、猎人开枪
- **发言投票**：玩家发言、投票淘汰

#### 数据结构

```php
<?php
namespace App\GameLogic\Strategy;

class Werewolf
{
    const ROLE_VILLAGER = 1;    // 村民
    const ROLE_WEREWOLF = 2;    // 狼人
    const ROLE_SEER = 3;        // 预言家
    const ROLE_WITCH = 4;       // 女巫
    const ROLE_HUNTER = 5;      // 猎人
    
    const PHASE_NIGHT = 1;       // 夜晚
    const PHASE_DAY = 2;         // 白天
    const PHASE_VOTE = 3;        // 投票
    
    protected array $players = [];
    protected int $currentPhase = self::PHASE_NIGHT;
    protected int $currentRound = 0;
    protected array $nightActions = [];
    protected array $deadPlayers = [];
    
    /**
     * 初始化游戏
     */
    public function initialize(array $playerIds, array $roleConfig): void
    {
        $this->currentRound = 1;
        
        // 分配角色
        $roles = $this->distributeRoles($playerIds, $roleConfig);
        
        foreach ($playerIds as $index => $playerId) {
            $this->players[$playerId] = [
                'id' => $playerId,
                'role' => $roles[$index],
                'is_alive' => true,
                'is_sheriff' => false,
            ];
        }
    }
    
    /**
     * 分配角色
     */
    protected function distributeRoles(array $playerIds, array $roleConfig): array
    {
        $roles = [];
        
        // 根据配置生成角色列表
        foreach ($roleConfig as $role => $count) {
            for ($i = 0; $i < $count; $i++) {
                $roles[] = $role;
            }
        }
        
        // 洗牌
        shuffle($roles);
        
        return $roles;
    }
    
    /**
     * 夜晚阶段
     */
    public function nightPhase(): array
    {
        $this->currentPhase = self::PHASE_NIGHT;
        $this->nightActions = [];
        
        return [
            'phase' => 'night',
            'round' => $this->currentRound,
            'message' => '天黑请闭眼',
        ];
    }
    
    /**
     * 狼人杀人
     */
    public function werewolfKill(int $wolfId, int $targetId): void
    {
        // 验证狼人身份
        if ($this->players[$wolfId]['role'] != self::ROLE_WEREWOLF) {
            throw new \Exception('Player is not a werewolf');
        }
        
        // 验证目标存活
        if (!$this->players[$targetId]['is_alive']) {
            throw new \Exception('Target is already dead');
        }
        
        // 记录杀人动作
        $this->nightActions['werewolf_kill'] = $targetId;
    }
    
    /**
     * 预言家验人
     */
    public function seerCheck(int $seerId, int $targetId): array
    {
        // 验证预言家身份
        if ($this->players[$seerId]['role'] != self::ROLE_SEER) {
            throw new \Exception('Player is not a seer');
        }
        
        // 返回目标身份（狼人或好人）
        $isWerewolf = $this->players[$targetId]['role'] == self::ROLE_WEREWOLF;
        
        $this->nightActions['seer_check'] = [
            'target' => $targetId,
            'result' => $isWerewolf ? 'werewolf' : 'good',
        ];
        
        return [
            'target_id' => $targetId,
            'is_werewolf' => $isWerewolf,
        ];
    }
    
    /**
     * 女巫使用技能
     */
    public function witchAction(int $witchId, string $action, ?int $targetId = null): void
    {
        // 验证女巫身份
        $witch = $this->players[$witchId];
        
        if ($witch['role'] != self::ROLE_WITCH) {
            throw new \Exception('Player is not a witch');
        }
        
        if ($action == 'save') {
            // 使用解药
            $killedId = $this->nightActions['werewolf_kill'] ?? null;
            
            if (!$killedId) {
                throw new \Exception('No one was killed tonight');
            }
            
            $this->nightActions['witch_save'] = $killedId;
            
        } elseif ($action == 'poison') {
            // 使用毒药
            if (!$targetId || !$this->players[$targetId]['is_alive']) {
                throw new \Exception('Invalid target');
            }
            
            $this->nightActions['witch_poison'] = $targetId;
        }
    }
    
    /**
     * 处理夜晚结果
     */
    public function processNightResult(): array
    {
        $result = [
            'died' => [],
            'saved' => null,
        ];
        
        // 1. 检查狼人杀人
        $killedId = $this->nightActions['werewolf_kill'] ?? null;
        
        // 2. 检查女巫解药
        $savedId = $this->nightActions['witch_save'] ?? null;
        
        if ($killedId && $killedId != $savedId) {
            $this->players[$killedId]['is_alive'] = false;
            $this->deadPlayers[] = $killedId;
            $result['died'][] = $killedId;
        } elseif ($savedId) {
            $result['saved'] = $savedId;
        }
        
        // 3. 检查女巫毒药
        $poisonedId = $this->nightActions['witch_poison'] ?? null;
        
        if ($poisonedId) {
            $this->players[$poisonedId]['is_alive'] = false;
            $this->deadPlayers[] = $poisonedId;
            $result['died'][] = $poisonedId;
        }
        
        return $result;
    }
    
    /**
     * 白天投票
     */
    public function dayVote(array $votes): array
    {
        $voteCount = [];
        
        // 统计投票
        foreach ($votes as $voterId => $targetId) {
            // 验证投票者存活
            if (!$this->players[$voterId]['is_alive']) {
                continue;
            }
            
            $voteCount[$targetId] = ($voteCount[$targetId] ?? 0) + 1;
        }
        
        // 找出票数最多的玩家
        arsort($voteCount);
        $eliminatedId = array_key_first($voteCount);
        $maxVotes = $voteCount[$eliminatedId];
        
        // 淘汰玩家
        $this->players[$eliminatedId]['is_alive'] = false;
        $this->deadPlayers[] = $eliminatedId;
        
        return [
            'eliminated' => $eliminatedId,
            'votes' => $maxVotes,
            'vote_detail' => $voteCount,
        ];
    }
    
    /**
     * 检查游戏是否结束
     */
    public function checkGameOver(): ?array
    {
        $aliveWerewolves = 0;
        $aliveVillagers = 0;
        
        foreach ($this->players as $player) {
            if (!$player['is_alive']) {
                continue;
            }
            
            if ($player['role'] == self::ROLE_WEREWOLF) {
                $aliveWerewolves++;
            } else {
                $aliveVillagers++;
            }
        }
        
        // 狼人全灭
        if ($aliveWerewolves == 0) {
            return [
                'winner' => 'villagers',
                'reason' => 'all_werewolves_dead',
            ];
        }
        
        // 狼人数量 >= 好人数量
        if ($aliveWerewolves >= $aliveVillagers) {
            return [
                'winner' => 'werewolves',
                'reason' => 'werewolves_majority',
            ];
        }
        
        return null;
    }
}
```

---

## 四、实时对战游戏设计

### 4.1 核心概念

#### 实时对战特点
- **帧同步**：所有客户端保持相同帧率
- **状态同步**：定期同步游戏状态
- **延迟补偿**：预测、插值、回滚
- **作弊检测**：服务端权威验证

### 4.2 状态同步架构

```php
<?php
namespace App\Service\Game;

use Hyperf\Di\Annotation\Inject;
use Hyperf\Redis\Redis;

class RealtimeBattleService
{
    #[Inject]
    protected Redis $redis;
    
    const TICK_RATE = 20; // 20帧/秒
    const TICK_INTERVAL = 50; // 50ms
    
    /**
     * 初始化实时战斗
     */
    public function initBattle(int $roomId, array $players): void
    {
        $battleState = [
            'room_id' => $roomId,
            'players' => $players,
            'entities' => [],
            'tick' => 0,
            'started_at' => microtime(true),
        ];
        
        // 初始化玩家实体
        foreach ($players as $player) {
            $battleState['entities'][$player['id']] = [
                'id' => $player['id'],
                'type' => 'player',
                'position' => ['x' => 0, 'y' => 0, 'z' => 0],
                'rotation' => ['x' => 0, 'y' => 0, 'z' => 0],
                'velocity' => ['x' => 0, 'y' => 0, 'z' => 0],
                'health' => 100,
                'status' => 'alive',
            ];
        }
        
        // 保存到 Redis
        $this->saveBattleState($roomId, $battleState);
        
        // 启动游戏循环（协程）
        go(function () use ($roomId) {
            $this->gameLoop($roomId);
        });
    }
    
    /**
     * 游戏主循环
     */
    protected function gameLoop(int $roomId): void
    {
        while (true) {
            $startTime = microtime(true);
            
            // 1. 获取当前状态
            $state = $this->getBattleState($roomId);
            
            if (!$state) {
                break; // 战斗已结束
            }
            
            // 2. 处理玩家输入
            $this->processPlayerInputs($roomId, $state);
            
            // 3. 更新游戏逻辑
            $this->updateGameLogic($state);
            
            // 4. 检测碰撞
            $this->detectCollisions($state);
            
            // 5. 增加 tick
            $state['tick']++;
            
            // 6. 保存状态
            $this->saveBattleState($roomId, $state);
            
            // 7. 广播状态（每5帧广播一次）
            if ($state['tick'] % 5 == 0) {
                $this->broadcastState($roomId, $state);
            }
            
            // 8. 检查游戏结束
            if ($this->checkBattleEnd($state)) {
                $this->endBattle($roomId, $state);
                break;
            }
            
            // 9. 等待下一帧
            $elapsed = (microtime(true) - $startTime) * 1000;
            $sleepTime = max(0, self::TICK_INTERVAL - $elapsed);
            usleep($sleepTime * 1000);
        }
    }
    
    /**
     * 处理玩家输入
     */
    protected function processPlayerInputs(int $roomId, array &$state): void
    {
        // 从 Redis 获取玩家输入队列
        $inputKey = "battle:input:{$roomId}";
        
        while ($input = $this->redis->lPop($inputKey)) {
            $input = json_decode($input, true);
            
            $playerId = $input['player_id'];
            $action = $input['action'];
            $timestamp = $input['timestamp'];
            
            // 验证输入合法性
            if (!$this->validateInput($state, $playerId, $action)) {
                continue;
            }
            
            // 应用输入
            $this->applyInput($state, $playerId, $action);
        }
    }
    
    /**
     * 验证输入合法性（防作弊）
     */
    protected function validateInput(array $state, int $playerId, array $action): bool
    {
        $entity = $state['entities'][$playerId] ?? null;
        
        if (!$entity || $entity['status'] != 'alive') {
            return false;
        }
        
        // 验证移动速度
        if ($action['type'] == 'move') {
            $velocity = $action['velocity'];
            $speed = sqrt($velocity['x']**2 + $velocity['y']**2 + $velocity['z']**2);
            
            // 最大速度限制
            if ($speed > 10) {
                return false; // 疑似加速外挂
            }
        }
        
        // 验证攻击冷却
        if ($action['type'] == 'attack') {
            $lastAttack = $entity['last_attack'] ?? 0;
            $cooldown = 1000; // 1秒冷却
            
            if (microtime(true) * 1000 - $lastAttack < $cooldown) {
                return false; // 攻击过快
            }
        }
        
        return true;
    }
    
    /**
     * 应用输入
     */
    protected function applyInput(array &$state, int $playerId, array $action): void
    {
        $entity = &$state['entities'][$playerId];
        
        switch ($action['type']) {
            case 'move':
                $entity['velocity'] = $action['velocity'];
                break;
                
            case 'attack':
                // 创建攻击实体
                $state['entities']['attack_' . uniqid()] = [
                    'type' => 'projectile',
                    'owner_id' => $playerId,
                    'position' => $entity['position'],
                    'velocity' => $action['direction'],
                    'damage' => 10,
                    'created_at' => $state['tick'],
                ];
                
                $entity['last_attack'] = microtime(true) * 1000;
                break;
                
            case 'skill':
                // 使用技能
                $this->useSkill($state, $playerId, $action['skill_id']);
                break;
        }
    }
    
    /**
     * 更新游戏逻辑
     */
    protected function updateGameLogic(array &$state): void
    {
        foreach ($state['entities'] as $id => &$entity) {
            // 更新位置
            $entity['position']['x'] += $entity['velocity']['x'] * 0.05;
            $entity['position']['y'] += $entity['velocity']['y'] * 0.05;
            $entity['position']['z'] += $entity['velocity']['z'] * 0.05;
            
            // 清理过期实体
            if ($entity['type'] == 'projectile') {
                $lifetime = $state['tick'] - $entity['created_at'];
                if ($lifetime > 100) { // 5秒后消失
                    unset($state['entities'][$id]);
                }
            }
        }
    }
    
    /**
     * 碰撞检测
     */
    protected function detectCollisions(array &$state): void
    {
        $entities = $state['entities'];
        
        foreach ($entities as $id1 => $entity1) {
            if ($entity1['type'] != 'projectile') {
                continue;
            }
            
            foreach ($entities as $id2 => $entity2) {
                if ($entity2['type'] != 'player' || $entity2['status'] != 'alive') {
                    continue;
                }
                
                // 不能攻击自己
                if ($entity1['owner_id'] == $entity2['id']) {
                    continue;
                }
                
                // 计算距离
                $distance = $this->calculateDistance(
                    $entity1['position'],
                    $entity2['position']
                );
                
                // 碰撞半径
                if ($distance < 1.0) {
                    // 造成伤害
                    $entity2['health'] -= $entity1['damage'];
                    
                    // 移除子弹
                    unset($state['entities'][$id1]);
                    
                    // 检查死亡
                    if ($entity2['health'] <= 0) {
                        $entity2['status'] = 'dead';
                        $entity2['death_time'] = $state['tick'];
                    }
                    
                    break;
                }
            }
        }
    }
    
    /**
     * 计算距离
     */
    protected function calculateDistance(array $pos1, array $pos2): float
    {
        $dx = $pos1['x'] - $pos2['x'];
        $dy = $pos1['y'] - $pos2['y'];
        $dz = $pos1['z'] - $pos2['z'];
        
        return sqrt($dx**2 + $dy**2 + $dz**2);
    }
    
    /**
     * 广播状态
     */
    protected function broadcastState(int $roomId, array $state): void
    {
        // 只广播必要的数据
        $broadcastData = [
            'tick' => $state['tick'],
            'entities' => array_map(function ($entity) {
                return [
                    'id' => $entity['id'],
                    'position' => $entity['position'],
                    'rotation' => $entity['rotation'],
                    'health' => $entity['health'],
                    'status' => $entity['status'],
                ];
            }, $state['entities']),
        ];
        
        // 推送给所有玩家
        $this->pushToRoom($roomId, 'battle.state', $broadcastData);
    }
}
```

---

## 五、游戏安全与防作弊

### 5.1 常见作弊手段

```
1. 修改客户端数据
   - 修改内存数据（金币、生命值）
   - 修改配置文件
   - 防护：服务端权威验证

2. 加速外挂
   - 加快游戏速度
   - 防护：服务端时间戳校验

3. 透视外挂
   - 查看敌方位置
   - 防护：视野范围限制

4. 自动瞄准
   - 自动锁定目标
   - 防护：操作频率检测

5. 脚本外挂
   - 自动打怪、自动任务
   - 防护：行为模式分析
```

### 5.2 防作弊策略

```php
<?php
namespace App\Service\Game;

class AntiCheatService
{
    /**
     * 验证游戏结果
     */
    public function validateGameResult(array $battleLog): bool
    {
        // 1. 时间校验
        $duration = $battleLog['duration'];
        $minDuration = 60; // 最少60秒
        
        if ($duration < $minDuration) {
            $this->logCheat('游戏时间过短', $battleLog);
            return false;
        }
        
        // 2. 分数校验
        $score = $battleLog['score'];
        $maxPossibleScore = $duration * 10;
        
        if ($score > $maxPossibleScore) {
            $this->logCheat('分数异常', $battleLog);
            return false;
        }
        
        // 3. 操作频率校验
        $actions = $battleLog['actions'];
        $avgInterval = $duration / count($actions);
        
        if ($avgInterval < 0.1) { // 平均每0.1秒一个操作
            $this->logCheat('操作频率异常', $battleLog);
            return false;
        }
        
        return true;
    }
    
    /**
     * 记录作弊日志
     */
    private function logCheat(string $reason, array $data): void
    {
        // 记录到日志
        // 可以触发封禁流程
    }
}
```

---

**文档待续，下一部分将包含：**
- 排行榜系统设计
- 成就系统设计
- 道具系统设计
- 社交系统设计
- 数据统计与分析
