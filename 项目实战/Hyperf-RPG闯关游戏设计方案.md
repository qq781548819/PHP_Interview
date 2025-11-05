# Hyperf RPG 角色升级闯关游戏设计方案

> 基于 Hyperf 框架的 RPG 闯关游戏完整设计方案

---

## 目录

- [一、RPG 游戏核心概念](#一rpg-游戏核心概念)
- [二、角色系统设计](#二角色系统设计)
- [三、关卡系统设计](#三关卡系统设计)
- [四、战斗系统设计](#四战斗系统设计)
- [五、装备系统设计](#五装备系统设计)
- [六、技能系统设计](#六技能系统设计)
- [七、成长系统设计](#七成长系统设计)
- [八、数值策划](#八数值策划)

---

## 一、RPG 游戏核心概念

### 1.1 RPG 游戏特点

#### 核心玩法
```
1. 角色养成
   - 等级提升
   - 属性成长
   - 技能学习
   - 装备收集

2. 关卡闯关
   - PVE 战斗
   - 剧情推进
   - 资源获取
   - 难度递增

3. 数值成长
   - 经验积累
   - 属性增长
   - 战力提升
   - 装备强化

4. 策略搭配
   - 技能组合
   - 装备搭配
   - 阵容配置
   - 战术选择
```

### 1.2 游戏循环

```
┌─────────────────────────────────────────────────────────────┐
│                     游戏循环流程                             │
│                                                              │
│  进入游戏 → 选择关卡 → 战斗 → 获得奖励 → 角色升级            │
│      ↑                                          ↓            │
│      └──────── 强化装备 ← 合成道具 ←────────────┘            │
└─────────────────────────────────────────────────────────────┘
```

---

## 二、角色系统设计

### 2.1 数据库设计

```sql
-- 角色表
CREATE TABLE `game_characters` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT '角色ID',
  `player_id` BIGINT UNSIGNED NOT NULL COMMENT '玩家ID',
  `char_name` VARCHAR(50) NOT NULL COMMENT '角色名称',
  `char_class` TINYINT NOT NULL COMMENT '职业：1-战士 2-法师 3-刺客 4-射手 5-牧师',
  `level` INT NOT NULL DEFAULT 1 COMMENT '等级',
  `exp` BIGINT NOT NULL DEFAULT 0 COMMENT '当前经验值',
  `exp_max` BIGINT NOT NULL DEFAULT 100 COMMENT '升级所需经验',
  
  -- 基础属性
  `hp` INT NOT NULL DEFAULT 100 COMMENT '当前生命值',
  `hp_max` INT NOT NULL DEFAULT 100 COMMENT '最大生命值',
  `mp` INT NOT NULL DEFAULT 100 COMMENT '当前魔法值',
  `mp_max` INT NOT NULL DEFAULT 100 COMMENT '最大魔法值',
  `attack` INT NOT NULL DEFAULT 10 COMMENT '攻击力',
  `defense` INT NOT NULL DEFAULT 5 COMMENT '防御力',
  `magic_attack` INT NOT NULL DEFAULT 10 COMMENT '魔法攻击',
  `magic_defense` INT NOT NULL DEFAULT 5 COMMENT '魔法防御',
  `speed` INT NOT NULL DEFAULT 10 COMMENT '速度',
  `critical_rate` DECIMAL(5,2) NOT NULL DEFAULT 5.00 COMMENT '暴击率(%)',
  `critical_damage` DECIMAL(5,2) NOT NULL DEFAULT 150.00 COMMENT '暴击伤害(%)',
  `dodge_rate` DECIMAL(5,2) NOT NULL DEFAULT 5.00 COMMENT '闪避率(%)',
  `hit_rate` DECIMAL(5,2) NOT NULL DEFAULT 95.00 COMMENT '命中率(%)',
  
  -- 属性点（可分配）
  `strength` INT NOT NULL DEFAULT 0 COMMENT '力量（影响攻击力、生命值）',
  `intelligence` INT NOT NULL DEFAULT 0 COMMENT '智力（影响魔攻、魔法值）',
  `agility` INT NOT NULL DEFAULT 0 COMMENT '敏捷（影响速度、闪避）',
  `vitality` INT NOT NULL DEFAULT 0 COMMENT '体质（影响生命值、防御）',
  `free_points` INT NOT NULL DEFAULT 0 COMMENT '可分配属性点',
  
  -- 战力
  `combat_power` INT NOT NULL DEFAULT 0 COMMENT '战斗力（综合评分）',
  
  -- 关卡进度
  `current_chapter` INT NOT NULL DEFAULT 1 COMMENT '当前章节',
  `current_stage` INT NOT NULL DEFAULT 1 COMMENT '当前关卡',
  `max_chapter` INT NOT NULL DEFAULT 1 COMMENT '最高章节',
  `max_stage` INT NOT NULL DEFAULT 1 COMMENT '最高关卡',
  
  -- 装备槽位（存储装备ID）
  `weapon_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '武器',
  `armor_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '护甲',
  `helmet_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '头盔',
  `boots_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '鞋子',
  `accessory1_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '饰品1',
  `accessory2_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '饰品2',
  
  -- 技能槽位（存储技能ID）
  `skill_slots` JSON DEFAULT NULL COMMENT '技能槽位 [skill_id1, skill_id2, ...]',
  
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_player_id` (`player_id`),
  KEY `idx_level` (`level`),
  KEY `idx_combat_power` (`combat_power`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='游戏角色表';

-- 角色职业配置表（静态数据）
CREATE TABLE `character_classes` (
  `id` INT UNSIGNED AUTO_INCREMENT,
  `class_id` TINYINT NOT NULL COMMENT '职业ID',
  `class_name` VARCHAR(50) NOT NULL COMMENT '职业名称',
  `description` TEXT COMMENT '职业描述',
  
  -- 初始属性
  `base_hp` INT NOT NULL COMMENT '基础生命值',
  `base_mp` INT NOT NULL COMMENT '基础魔法值',
  `base_attack` INT NOT NULL COMMENT '基础攻击力',
  `base_defense` INT NOT NULL COMMENT '基础防御力',
  `base_magic_attack` INT NOT NULL COMMENT '基础魔攻',
  `base_magic_defense` INT NOT NULL COMMENT '基础魔防',
  `base_speed` INT NOT NULL COMMENT '基础速度',
  
  -- 成长系数（每级增长）
  `hp_growth` DECIMAL(5,2) NOT NULL COMMENT '生命值成长',
  `mp_growth` DECIMAL(5,2) NOT NULL COMMENT '魔法值成长',
  `attack_growth` DECIMAL(5,2) NOT NULL COMMENT '攻击力成长',
  `defense_growth` DECIMAL(5,2) NOT NULL COMMENT '防御力成长',
  `magic_attack_growth` DECIMAL(5,2) NOT NULL COMMENT '魔攻成长',
  `magic_defense_growth` DECIMAL(5,2) NOT NULL COMMENT '魔防成长',
  `speed_growth` DECIMAL(5,2) NOT NULL COMMENT '速度成长',
  
  -- 属性影响系数
  `strength_hp_ratio` DECIMAL(5,2) NOT NULL DEFAULT 10.00 COMMENT '力量对生命的影响',
  `strength_attack_ratio` DECIMAL(5,2) NOT NULL DEFAULT 2.00 COMMENT '力量对攻击的影响',
  `intelligence_mp_ratio` DECIMAL(5,2) NOT NULL DEFAULT 10.00 COMMENT '智力对魔法的影响',
  `intelligence_magic_attack_ratio` DECIMAL(5,2) NOT NULL DEFAULT 2.00 COMMENT '智力对魔攻的影响',
  `agility_speed_ratio` DECIMAL(5,2) NOT NULL DEFAULT 0.50 COMMENT '敏捷对速度的影响',
  `agility_dodge_ratio` DECIMAL(5,2) NOT NULL DEFAULT 0.30 COMMENT '敏捷对闪避的影响',
  `vitality_hp_ratio` DECIMAL(5,2) NOT NULL DEFAULT 15.00 COMMENT '体质对生命的影响',
  `vitality_defense_ratio` DECIMAL(5,2) NOT NULL DEFAULT 1.00 COMMENT '体质对防御的影响',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_class_id` (`class_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色职业配置表';
```

### 2.2 角色服务实现

```php
<?php
namespace App\Service\Game;

use Hyperf\Di\Annotation\Inject;
use Hyperf\DbConnection\Db;
use App\Dao\CharacterDao;

class CharacterService
{
    #[Inject]
    protected CharacterDao $characterDao;
    
    /**
     * 创建角色
     */
    public function createCharacter(int $playerId, string $charName, int $classId): array
    {
        // 获取职业配置
        $classConfig = $this->getClassConfig($classId);
        
        if (!$classConfig) {
            throw new \Exception('Invalid class ID');
        }
        
        // 初始化角色数据
        $characterData = [
            'player_id' => $playerId,
            'char_name' => $charName,
            'char_class' => $classId,
            'level' => 1,
            'exp' => 0,
            'exp_max' => $this->calculateExpForLevel(1),
            
            // 基础属性
            'hp' => $classConfig['base_hp'],
            'hp_max' => $classConfig['base_hp'],
            'mp' => $classConfig['base_mp'],
            'mp_max' => $classConfig['base_mp'],
            'attack' => $classConfig['base_attack'],
            'defense' => $classConfig['base_defense'],
            'magic_attack' => $classConfig['base_magic_attack'],
            'magic_defense' => $classConfig['base_magic_defense'],
            'speed' => $classConfig['base_speed'],
            
            // 初始属性点
            'strength' => 5,
            'intelligence' => 5,
            'agility' => 5,
            'vitality' => 5,
            'free_points' => 0,
            
            'combat_power' => 0,
            'skill_slots' => json_encode([]),
        ];
        
        // 计算战力
        $characterData['combat_power'] = $this->calculateCombatPower($characterData);
        
        // 创建角色
        $charId = $this->characterDao->insert($characterData);
        
        // 初始化背包
        $this->initializeInventory($charId);
        
        // 学习初始技能
        $this->learnInitialSkills($charId, $classId);
        
        return $this->characterDao->findById($charId);
    }
    
    /**
     * 获取角色信息
     */
    public function getCharacter(int $charId): ?array
    {
        $character = $this->characterDao->findById($charId);
        
        if (!$character) {
            return null;
        }
        
        // 附加装备信息
        $character['equipment'] = $this->getEquipmentInfo($character);
        
        // 附加技能信息
        $character['skills'] = $this->getSkillsInfo($character);
        
        return $character;
    }
    
    /**
     * 获得经验
     */
    public function gainExp(int $charId, int $exp): array
    {
        $character = $this->characterDao->findById($charId);
        
        if (!$character) {
            throw new \Exception('Character not found');
        }
        
        $result = [
            'exp_gained' => $exp,
            'level_up' => false,
            'old_level' => $character['level'],
            'new_level' => $character['level'],
            'rewards' => [],
        ];
        
        // 增加经验
        $currentExp = $character['exp'] + $exp;
        $currentLevel = $character['level'];
        $leveledUp = false;
        
        // 检查升级
        while ($currentExp >= $character['exp_max']) {
            // 升级
            $currentExp -= $character['exp_max'];
            $currentLevel++;
            $leveledUp = true;
            
            // 更新升级所需经验
            $character['exp_max'] = $this->calculateExpForLevel($currentLevel);
            
            // 升级奖励
            $result['rewards'][] = $this->getLevelUpRewards($currentLevel);
        }
        
        if ($leveledUp) {
            // 更新角色属性
            $this->levelUp($charId, $currentLevel);
            $result['level_up'] = true;
            $result['new_level'] = $currentLevel;
        }
        
        // 更新经验
        $this->characterDao->update($charId, [
            'exp' => $currentExp,
            'exp_max' => $character['exp_max'],
        ]);
        
        return $result;
    }
    
    /**
     * 升级处理
     */
    protected function levelUp(int $charId, int $newLevel): void
    {
        $character = $this->characterDao->findById($charId);
        $classConfig = $this->getClassConfig($character['char_class']);
        
        // 计算新属性
        $newAttributes = $this->calculateAttributesForLevel($character, $classConfig, $newLevel);
        
        // 获得自由属性点（每级5点）
        $newAttributes['free_points'] = $character['free_points'] + 5;
        
        // 更新角色
        $this->characterDao->update($charId, $newAttributes);
    }
    
    /**
     * 计算等级属性
     */
    protected function calculateAttributesForLevel(array $character, array $classConfig, int $level): array
    {
        // 基础属性成长
        $levelGap = $level - 1;
        
        $attributes = [
            'level' => $level,
            'hp_max' => $classConfig['base_hp'] + ($classConfig['hp_growth'] * $levelGap),
            'mp_max' => $classConfig['base_mp'] + ($classConfig['mp_growth'] * $levelGap),
            'attack' => $classConfig['base_attack'] + ($classConfig['attack_growth'] * $levelGap),
            'defense' => $classConfig['base_defense'] + ($classConfig['defense_growth'] * $levelGap),
            'magic_attack' => $classConfig['base_magic_attack'] + ($classConfig['magic_attack_growth'] * $levelGap),
            'magic_defense' => $classConfig['base_magic_defense'] + ($classConfig['magic_defense_growth'] * $levelGap),
            'speed' => $classConfig['base_speed'] + ($classConfig['speed_growth'] * $levelGap),
        ];
        
        // 加上属性点的影响
        $attributes['hp_max'] += $character['strength'] * $classConfig['strength_hp_ratio'];
        $attributes['hp_max'] += $character['vitality'] * $classConfig['vitality_hp_ratio'];
        $attributes['mp_max'] += $character['intelligence'] * $classConfig['intelligence_mp_ratio'];
        $attributes['attack'] += $character['strength'] * $classConfig['strength_attack_ratio'];
        $attributes['defense'] += $character['vitality'] * $classConfig['vitality_defense_ratio'];
        $attributes['magic_attack'] += $character['intelligence'] * $classConfig['intelligence_magic_attack_ratio'];
        $attributes['speed'] += $character['agility'] * $classConfig['agility_speed_ratio'];
        
        // 恢复满血满蓝
        $attributes['hp'] = $attributes['hp_max'];
        $attributes['mp'] = $attributes['mp_max'];
        
        // 重新计算战力
        $attributes['combat_power'] = $this->calculateCombatPower($attributes);
        
        return $attributes;
    }
    
    /**
     * 分配属性点
     */
    public function allocatePoints(int $charId, array $points): array
    {
        // $points = ['strength' => 3, 'agility' => 2, ...]
        
        $character = $this->characterDao->findById($charId);
        $totalPoints = array_sum($points);
        
        // 检查可用点数
        if ($totalPoints > $character['free_points']) {
            throw new \Exception('Not enough free points');
        }
        
        // 更新属性点
        $updateData = [
            'strength' => $character['strength'] + ($points['strength'] ?? 0),
            'intelligence' => $character['intelligence'] + ($points['intelligence'] ?? 0),
            'agility' => $character['agility'] + ($points['agility'] ?? 0),
            'vitality' => $character['vitality'] + ($points['vitality'] ?? 0),
            'free_points' => $character['free_points'] - $totalPoints,
        ];
        
        // 重新计算属性
        $classConfig = $this->getClassConfig($character['char_class']);
        $newAttributes = $this->calculateAttributesForLevel(
            array_merge($character, $updateData),
            $classConfig,
            $character['level']
        );
        
        $updateData = array_merge($updateData, $newAttributes);
        
        // 更新数据库
        $this->characterDao->update($charId, $updateData);
        
        return $this->getCharacter($charId);
    }
    
    /**
     * 计算战斗力
     */
    protected function calculateCombatPower(array $character): int
    {
        $power = 0;
        
        // 基础属性权重
        $power += $character['hp_max'] * 0.5;
        $power += $character['mp_max'] * 0.3;
        $power += $character['attack'] * 10;
        $power += $character['defense'] * 8;
        $power += $character['magic_attack'] * 10;
        $power += $character['magic_defense'] * 8;
        $power += $character['speed'] * 5;
        
        // 暴击、闪避等
        $power += ($character['critical_rate'] ?? 0) * 20;
        $power += ($character['dodge_rate'] ?? 0) * 20;
        
        return (int)$power;
    }
    
    /**
     * 计算升级所需经验
     */
    protected function calculateExpForLevel(int $level): int
    {
        // 指数增长公式
        return 100 * pow($level, 1.5);
    }
    
    /**
     * 获取升级奖励
     */
    protected function getLevelUpRewards(int $level): array
    {
        $rewards = [
            'coins' => $level * 100,
            'items' => [],
        ];
        
        // 特定等级奖励
        if ($level % 10 == 0) {
            $rewards['items'][] = [
                'item_id' => 1001,
                'count' => 1,
            ];
        }
        
        return $rewards;
    }
}
```

---

## 三、关卡系统设计

### 3.1 关卡数据库设计

```sql
-- 关卡配置表（静态数据）
CREATE TABLE `stage_configs` (
  `id` INT UNSIGNED AUTO_INCREMENT,
  `chapter` INT NOT NULL COMMENT '章节',
  `stage` INT NOT NULL COMMENT '关卡',
  `stage_name` VARCHAR(100) NOT NULL COMMENT '关卡名称',
  `stage_type` TINYINT NOT NULL DEFAULT 1 COMMENT '类型：1-普通 2-精英 3-BOSS',
  `difficulty` TINYINT NOT NULL DEFAULT 1 COMMENT '难度：1-简单 2-普通 3-困难 4-噩梦',
  `required_level` INT NOT NULL DEFAULT 1 COMMENT '要求等级',
  `required_power` INT NOT NULL DEFAULT 0 COMMENT '推荐战力',
  
  -- 关卡配置
  `enemy_waves` JSON NOT NULL COMMENT '敌人波次配置',
  `map_data` JSON DEFAULT NULL COMMENT '地图数据',
  `time_limit` INT DEFAULT NULL COMMENT '时间限制（秒）',
  `max_deaths` INT DEFAULT 0 COMMENT '最大死亡次数（0=无限）',
  
  -- 奖励配置
  `rewards` JSON NOT NULL COMMENT '通关奖励',
  `first_clear_rewards` JSON DEFAULT NULL COMMENT '首次通关奖励',
  `star_rewards` JSON DEFAULT NULL COMMENT '三星奖励',
  
  -- 消耗
  `energy_cost` INT NOT NULL DEFAULT 10 COMMENT '体力消耗',
  
  -- 三星条件
  `three_star_conditions` JSON DEFAULT NULL COMMENT '三星条件',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_chapter_stage` (`chapter`, `stage`),
  KEY `idx_difficulty` (`difficulty`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='关卡配置表';

-- 玩家关卡进度表
CREATE TABLE `player_stage_progress` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT,
  `player_id` BIGINT UNSIGNED NOT NULL,
  `char_id` BIGINT UNSIGNED NOT NULL,
  `chapter` INT NOT NULL,
  `stage` INT NOT NULL,
  `is_cleared` TINYINT NOT NULL DEFAULT 0 COMMENT '是否通关：0-否 1-是',
  `stars` TINYINT NOT NULL DEFAULT 0 COMMENT '获得星数：0-3',
  `best_time` INT DEFAULT NULL COMMENT '最佳通关时间（秒）',
  `clear_count` INT NOT NULL DEFAULT 0 COMMENT '通关次数',
  `first_cleared_at` DATETIME DEFAULT NULL COMMENT '首次通关时间',
  `last_cleared_at` DATETIME DEFAULT NULL COMMENT '最后通关时间',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_player_stage` (`player_id`, `chapter`, `stage`),
  KEY `idx_char_id` (`char_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='玩家关卡进度表';

-- 关卡战斗记录表
CREATE TABLE `stage_battle_logs` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT,
  `player_id` BIGINT UNSIGNED NOT NULL,
  `char_id` BIGINT UNSIGNED NOT NULL,
  `chapter` INT NOT NULL,
  `stage` INT NOT NULL,
  `is_win` TINYINT NOT NULL COMMENT '是否胜利：0-失败 1-胜利',
  `stars` TINYINT NOT NULL DEFAULT 0 COMMENT '获得星数',
  `battle_time` INT NOT NULL COMMENT '战斗时长（秒）',
  `damage_dealt` BIGINT NOT NULL DEFAULT 0 COMMENT '造成伤害',
  `damage_taken` BIGINT NOT NULL DEFAULT 0 COMMENT '承受伤害',
  `battle_log` LONGTEXT COMMENT '战斗详细日志（JSON）',
  `rewards` JSON DEFAULT NULL COMMENT '获得奖励',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_player_id` (`player_id`),
  KEY `idx_char_id` (`char_id`),
  KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='关卡战斗记录表';
```

### 3.2 关卡服务实现

```php
<?php
namespace App\Service\Game;

use Hyperf\Di\Annotation\Inject;
use Hyperf\DbConnection\Db;

class StageService
{
    #[Inject]
    protected CharacterService $characterService;
    
    #[Inject]
    protected BattleService $battleService;
    
    /**
     * 开始关卡
     */
    public function startStage(int $playerId, int $charId, int $chapter, int $stage): array
    {
        // 1. 获取关卡配置
        $stageConfig = $this->getStageConfig($chapter, $stage);
        
        if (!$stageConfig) {
            throw new \Exception('Stage not found');
        }
        
        // 2. 检查角色
        $character = $this->characterService->getCharacter($charId);
        
        if (!$character || $character['player_id'] != $playerId) {
            throw new \Exception('Invalid character');
        }
        
        // 3. 检查是否解锁
        if (!$this->isStageUnlocked($playerId, $chapter, $stage)) {
            throw new \Exception('Stage not unlocked');
        }
        
        // 4. 检查等级要求
        if ($character['level'] < $stageConfig['required_level']) {
            throw new \Exception('Level too low');
        }
        
        // 5. 检查战力要求
        if ($character['combat_power'] < $stageConfig['required_power']) {
            throw new \Exception('Combat power too low');
        }
        
        // 6. 检查体力
        if (!$this->hasEnoughEnergy($playerId, $stageConfig['energy_cost'])) {
            throw new \Exception('Not enough energy');
        }
        
        // 7. 扣除体力
        $this->consumeEnergy($playerId, $stageConfig['energy_cost']);
        
        // 8. 初始化战斗
        $battleId = $this->battleService->initBattle($character, $stageConfig);
        
        return [
            'battle_id' => $battleId,
            'stage_config' => $stageConfig,
            'character' => $character,
        ];
    }
    
    /**
     * 结束关卡
     */
    public function finishStage(int $playerId, int $charId, int $chapter, int $stage, array $battleResult): array
    {
        $stageConfig = $this->getStageConfig($chapter, $stage);
        
        // 计算星数
        $stars = $this->calculateStars($stageConfig, $battleResult);
        
        // 计算奖励
        $rewards = $this->calculateRewards($stageConfig, $battleResult, $stars);
        
        // 更新进度
        $this->updateProgress($playerId, $charId, $chapter, $stage, $stars, $battleResult);
        
        // 发放奖励
        $this->grantRewards($playerId, $charId, $rewards);
        
        // 记录战斗日志
        $this->saveBattleLog($playerId, $charId, $chapter, $stage, $battleResult, $stars, $rewards);
        
        // 解锁下一关
        if ($battleResult['is_win']) {
            $this->unlockNextStage($playerId, $chapter, $stage);
        }
        
        return [
            'is_win' => $battleResult['is_win'],
            'stars' => $stars,
            'rewards' => $rewards,
            'next_stage_unlocked' => $battleResult['is_win'],
        ];
    }
    
    /**
     * 计算星数
     */
    protected function calculateStars(array $stageConfig, array $battleResult): int
    {
        if (!$battleResult['is_win']) {
            return 0;
        }
        
        $stars = 1; // 基础1星
        
        $conditions = json_decode($stageConfig['three_star_conditions'], true) ?? [];
        
        foreach ($conditions as $condition) {
            switch ($condition['type']) {
                case 'time_limit':
                    // 时间限制
                    if ($battleResult['battle_time'] <= $condition['value']) {
                        $stars++;
                    }
                    break;
                    
                case 'no_death':
                    // 不死亡
                    if ($battleResult['deaths'] == 0) {
                        $stars++;
                    }
                    break;
                    
                case 'hp_remain':
                    // 剩余生命值
                    if ($battleResult['hp_percent'] >= $condition['value']) {
                        $stars++;
                    }
                    break;
            }
        }
        
        return min($stars, 3);
    }
    
    /**
     * 计算奖励
     */
    protected function calculateRewards(array $stageConfig, array $battleResult, int $stars): array
    {
        $rewards = json_decode($stageConfig['rewards'], true);
        
        // 首次通关奖励
        if ($this->isFirstClear($battleResult['player_id'], $stageConfig['chapter'], $stageConfig['stage'])) {
            $firstClearRewards = json_decode($stageConfig['first_clear_rewards'], true);
            $rewards = array_merge_recursive($rewards, $firstClearRewards);
        }
        
        // 三星奖励
        if ($stars >= 3) {
            $starRewards = json_decode($stageConfig['star_rewards'], true);
            if ($starRewards) {
                $rewards = array_merge_recursive($rewards, $starRewards);
            }
        }
        
        return $rewards;
    }
    
    /**
     * 更新进度
     */
    protected function updateProgress(int $playerId, int $charId, int $chapter, int $stage, int $stars, array $battleResult): void
    {
        $progress = Db::table('player_stage_progress')
            ->where('player_id', $playerId)
            ->where('chapter', $chapter)
            ->where('stage', $stage)
            ->first();
        
        if ($progress) {
            // 更新已有记录
            $updateData = [
                'clear_count' => $progress->clear_count + 1,
                'last_cleared_at' => date('Y-m-d H:i:s'),
            ];
            
            if ($battleResult['is_win']) {
                $updateData['is_cleared'] = 1;
                
                // 更新最高星数
                if ($stars > $progress->stars) {
                    $updateData['stars'] = $stars;
                }
                
                // 更新最佳时间
                if (!$progress->best_time || $battleResult['battle_time'] < $progress->best_time) {
                    $updateData['best_time'] = $battleResult['battle_time'];
                }
                
                // 首次通关
                if (!$progress->first_cleared_at) {
                    $updateData['first_cleared_at'] = date('Y-m-d H:i:s');
                }
            }
            
            Db::table('player_stage_progress')
                ->where('id', $progress->id)
                ->update($updateData);
        } else {
            // 新建记录
            Db::table('player_stage_progress')->insert([
                'player_id' => $playerId,
                'char_id' => $charId,
                'chapter' => $chapter,
                'stage' => $stage,
                'is_cleared' => $battleResult['is_win'] ? 1 : 0,
                'stars' => $stars,
                'best_time' => $battleResult['battle_time'],
                'clear_count' => 1,
                'first_cleared_at' => $battleResult['is_win'] ? date('Y-m-d H:i:s') : null,
                'last_cleared_at' => date('Y-m-d H:i:s'),
            ]);
        }
    }
    
    /**
     * 检查关卡是否解锁
     */
    protected function isStageUnlocked(int $playerId, int $chapter, int $stage): bool
    {
        // 第一关总是解锁的
        if ($chapter == 1 && $stage == 1) {
            return true;
        }
        
        // 检查上一关是否通过
        $prevStage = $stage - 1;
        $prevChapter = $chapter;
        
        if ($prevStage < 1) {
            $prevChapter = $chapter - 1;
            // 获取上一章节的最后一关
            $prevStage = $this->getChapterMaxStage($prevChapter);
        }
        
        $prevProgress = Db::table('player_stage_progress')
            ->where('player_id', $playerId)
            ->where('chapter', $prevChapter)
            ->where('stage', $prevStage)
            ->where('is_cleared', 1)
            ->first();
        
        return $prevProgress !== null;
    }
}
```

---

## 四、战斗系统设计

### 4.1 战斗流程

```
┌─────────────────────────────────────────────────────────────┐
│                     回合制战斗流程                            │
│                                                              │
│  战斗开始 → 初始化 → 计算速度 → 排序行动顺序                  │
│                           ↓                                  │
│                     回合开始                                 │
│                           ↓                                  │
│              ┌──────────────────────┐                        │
│              │  当前角色行动          │                       │
│              │  - 选择目标           │                       │
│              │  - 使用技能/攻击      │                       │
│              │  - 计算伤害           │                       │
│              │  - 触发效果           │                       │
│              └──────────┬───────────┘                        │
│                         │                                    │
│                  检查是否结束 ────→ 是 → 结算奖励            │
│                         │                                    │
│                         否                                   │
│                         ↓                                    │
│                    下一个角色 ──→ 回合开始                    │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 战斗系统实现

```php
<?php
namespace App\Service\Game;

class BattleService
{
    /**
     * 初始化战斗
     */
    public function initBattle(array $character, array $stageConfig): string
    {
        $battleId = uniqid('battle_');
        
        // 初始化战斗状态
        $battleState = [
            'battle_id' => $battleId,
            'chapter' => $stageConfig['chapter'],
            'stage' => $stageConfig['stage'],
            'status' => 'ongoing', // ongoing, win, lose
            'current_round' => 1,
            'current_wave' => 1,
            'max_wave' => count(json_decode($stageConfig['enemy_waves'], true)),
            'start_time' => time(),
            
            // 玩家队伍
            'player_team' => [
                [
                    'id' => 'hero_' . $character['id'],
                    'type' => 'hero',
                    'char_id' => $character['id'],
                    'name' => $character['char_name'],
                    'level' => $character['level'],
                    'hp' => $character['hp_max'],
                    'hp_max' => $character['hp_max'],
                    'mp' => $character['mp_max'],
                    'mp_max' => $character['mp_max'],
                    'attack' => $character['attack'],
                    'defense' => $character['defense'],
                    'magic_attack' => $character['magic_attack'],
                    'magic_defense' => $character['magic_defense'],
                    'speed' => $character['speed'],
                    'critical_rate' => $character['critical_rate'],
                    'critical_damage' => $character['critical_damage'],
                    'dodge_rate' => $character['dodge_rate'],
                    'hit_rate' => $character['hit_rate'],
                    'buffs' => [],
                    'debuffs' => [],
                    'is_alive' => true,
                ],
            ],
            
            // 敌人队伍
            'enemy_team' => $this->generateEnemies($stageConfig, 1),
            
            // 战斗日志
            'battle_log' => [],
            
            // 统计数据
            'statistics' => [
                'total_damage_dealt' => 0,
                'total_damage_taken' => 0,
                'kills' => 0,
                'deaths' => 0,
            ],
        ];
        
        // 保存到 Redis
        $this->saveBattleState($battleId, $battleState);
        
        return $battleId;
    }
    
    /**
     * 执行战斗回合
     */
    public function executeTurn(string $battleId, array $action): array
    {
        $battleState = $this->getBattleState($battleId);
        
        if (!$battleState || $battleState['status'] != 'ongoing') {
            throw new \Exception('Battle not found or already ended');
        }
        
        // 1. 执行玩家行动
        $actionResult = $this->executeAction($battleState, $action);
        
        // 2. 记录日志
        $battleState['battle_log'][] = $actionResult;
        
        // 3. 检查战斗是否结束
        if ($this->checkBattleEnd($battleState)) {
            $battleState['status'] = $this->isPlayerWin($battleState) ? 'win' : 'lose';
            $battleState['end_time'] = time();
            $this->saveBattleState($battleId, $battleState);
            
            return [
                'battle_end' => true,
                'is_win' => $battleState['status'] == 'win',
                'action_result' => $actionResult,
                'battle_state' => $battleState,
            ];
        }
        
        // 4. 敌人AI回合
        $enemyActions = $this->enemyAI($battleState);
        
        foreach ($enemyActions as $enemyAction) {
            $enemyActionResult = $this->executeAction($battleState, $enemyAction);
            $battleState['battle_log'][] = $enemyActionResult;
            
            // 再次检查战斗结束
            if ($this->checkBattleEnd($battleState)) {
                $battleState['status'] = $this->isPlayerWin($battleState) ? 'win' : 'lose';
                $battleState['end_time'] = time();
                break;
            }
        }
        
        // 5. 回合结束处理（buff/debuff tick）
        $this->processRoundEnd($battleState);
        
        // 6. 增加回合数
        $battleState['current_round']++;
        
        // 7. 保存状态
        $this->saveBattleState($battleId, $battleState);
        
        return [
            'battle_end' => $battleState['status'] != 'ongoing',
            'is_win' => $battleState['status'] == 'win',
            'action_result' => $actionResult,
            'enemy_actions' => $enemyActions,
            'battle_state' => $battleState,
        ];
    }
    
    /**
     * 执行动作
     */
    protected function executeAction(array &$battleState, array $action): array
    {
        $attacker = $this->getUnit($battleState, $action['attacker_id']);
        $target = $this->getUnit($battleState, $action['target_id']);
        
        if (!$attacker || !$target || !$attacker['is_alive'] || !$target['is_alive']) {
            return ['type' => 'invalid', 'message' => 'Invalid action'];
        }
        
        $result = [
            'type' => $action['type'], // attack, skill
            'attacker' => $attacker,
            'target' => $target,
            'round' => $battleState['current_round'],
        ];
        
        switch ($action['type']) {
            case 'attack':
                $result = array_merge($result, $this->executeAttack($battleState, $attacker, $target));
                break;
                
            case 'skill':
                $result = array_merge($result, $this->executeSkill($battleState, $attacker, $target, $action['skill_id']));
                break;
                
            case 'item':
                $result = array_merge($result, $this->useItem($battleState, $attacker, $action['item_id']));
                break;
        }
        
        return $result;
    }
    
    /**
     * 执行普通攻击
     */
    protected function executeAttack(array &$battleState, array $attacker, array $target): array
    {
        // 1. 命中判定
        if (!$this->hitCheck($attacker, $target)) {
            return [
                'hit' => false,
                'message' => 'Miss!',
            ];
        }
        
        // 2. 计算伤害
        $damage = $this->calculateDamage($attacker, $target, 'physical');
        
        // 3. 暴击判定
        $isCritical = $this->criticalCheck($attacker);
        if ($isCritical) {
            $damage = $damage * ($attacker['critical_damage'] / 100);
        }
        
        // 4. 造成伤害
        $this->dealDamage($battleState, $target['id'], $damage);
        
        // 5. 更新统计
        $this->updateStatistics($battleState, $attacker, $damage);
        
        return [
            'hit' => true,
            'is_critical' => $isCritical,
            'damage' => (int)$damage,
            'target_hp' => $target['hp'],
            'target_died' => $target['hp'] <= 0,
        ];
    }
    
    /**
     * 计算伤害
     */
    protected function calculateDamage(array $attacker, array $target, string $damageType = 'physical'): float
    {
        if ($damageType == 'physical') {
            // 物理伤害公式：攻击力 - 防御力 * 系数
            $baseDamage = $attacker['attack'] - ($target['defense'] * 0.5);
        } else {
            // 魔法伤害公式：魔攻 - 魔防 * 系数
            $baseDamage = $attacker['magic_attack'] - ($target['magic_defense'] * 0.5);
        }
        
        // 最小伤害
        $baseDamage = max($baseDamage, $attacker['attack'] * 0.1);
        
        // 随机浮动 ±10%
        $randomFactor = mt_rand(90, 110) / 100;
        
        return $baseDamage * $randomFactor;
    }
    
    /**
     * 命中判定
     */
    protected function hitCheck(array $attacker, array $target): bool
    {
        $hitRate = $attacker['hit_rate'];
        $dodgeRate = $target['dodge_rate'];
        
        // 实际命中率 = 命中率 - 闪避率
        $actualHitRate = max($hitRate - $dodgeRate, 50); // 最低50%命中
        
        return mt_rand(1, 100) <= $actualHitRate;
    }
    
    /**
     * 暴击判定
     */
    protected function criticalCheck(array $attacker): bool
    {
        return mt_rand(1, 10000) <= ($attacker['critical_rate'] * 100);
    }
    
    /**
     * 造成伤害
     */
    protected function dealDamage(array &$battleState, string $unitId, float $damage): void
    {
        $unit = &$this->getUnitRef($battleState, $unitId);
        
        if (!$unit) {
            return;
        }
        
        $unit['hp'] = max(0, $unit['hp'] - $damage);
        
        if ($unit['hp'] <= 0) {
            $unit['is_alive'] = false;
        }
    }
    
    /**
     * 敌人AI
     */
    protected function enemyAI(array $battleState): array
    {
        $actions = [];
        
        foreach ($battleState['enemy_team'] as $enemy) {
            if (!$enemy['is_alive']) {
                continue;
            }
            
            // 简单AI：随机选择一个存活的玩家角色攻击
            $aliveHeroes = array_filter($battleState['player_team'], fn($h) => $h['is_alive']);
            
            if (empty($aliveHeroes)) {
                break;
            }
            
            $target = $aliveHeroes[array_rand($aliveHeroes)];
            
            $actions[] = [
                'type' => 'attack',
                'attacker_id' => $enemy['id'],
                'target_id' => $target['id'],
            ];
        }
        
        return $actions;
    }
    
    /**
     * 检查战斗是否结束
     */
    protected function checkBattleEnd(array $battleState): bool
    {
        // 玩家全灭
        $aliveHeroes = array_filter($battleState['player_team'], fn($h) => $h['is_alive']);
        if (empty($aliveHeroes)) {
            return true;
        }
        
        // 敌人全灭
        $aliveEnemies = array_filter($battleState['enemy_team'], fn($e) => $e['is_alive']);
        if (empty($aliveEnemies)) {
            // 检查是否还有下一波
            if ($battleState['current_wave'] < $battleState['max_wave']) {
                // 生成下一波敌人
                $battleState['current_wave']++;
                $battleState['enemy_team'] = $this->generateEnemies(
                    $battleState['stage_config'],
                    $battleState['current_wave']
                );
                return false;
            }
            
            return true;
        }
        
        return false;
    }
    
    /**
     * 判断玩家是否胜利
     */
    protected function isPlayerWin(array $battleState): bool
    {
        $aliveHeroes = array_filter($battleState['player_team'], fn($h) => $h['is_alive']);
        return !empty($aliveHeroes);
    }
}
```

---

## 五、装备系统设计

### 5.1 装备数据库设计

```sql
-- 装备配置表（静态数据）
CREATE TABLE `equipment_configs` (
  `id` INT UNSIGNED AUTO_INCREMENT,
  `equipment_id` INT NOT NULL COMMENT '装备ID',
  `equipment_name` VARCHAR(100) NOT NULL COMMENT '装备名称',
  `equipment_type` TINYINT NOT NULL COMMENT '类型：1-武器 2-护甲 3-头盔 4-鞋子 5-饰品',
  `equipment_slot` VARCHAR(20) NOT NULL COMMENT '装备槽位：weapon, armor, helmet, boots, accessory',
  `quality` TINYINT NOT NULL COMMENT '品质：1-白色 2-绿色 3-蓝色 4-紫色 5-橙色 6-红色',
  `required_level` INT NOT NULL DEFAULT 1 COMMENT '需求等级',
  `required_class` VARCHAR(50) DEFAULT NULL COMMENT '职业限制（逗号分隔）',
  
  -- 基础属性
  `attack` INT NOT NULL DEFAULT 0,
  `defense` INT NOT NULL DEFAULT 0,
  `magic_attack` INT NOT NULL DEFAULT 0,
  `magic_defense` INT NOT NULL DEFAULT 0,
  `hp` INT NOT NULL DEFAULT 0,
  `mp` INT NOT NULL DEFAULT 0,
  `speed` INT NOT NULL DEFAULT 0,
  `critical_rate` DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  `critical_damage` DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  `dodge_rate` DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  `hit_rate` DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  
  -- 附加属性
  `extra_attributes` JSON DEFAULT NULL COMMENT '额外属性',
  
  -- 特殊效果
  `special_effects` JSON DEFAULT NULL COMMENT '特殊效果',
  
  -- 强化相关
  `max_enhance_level` INT NOT NULL DEFAULT 10 COMMENT '最大强化等级',
  `enhance_base_cost` INT NOT NULL DEFAULT 100 COMMENT '强化基础费用',
  
  `description` TEXT COMMENT '描述',
  `icon_url` VARCHAR(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_equipment_id` (`equipment_id`),
  KEY `idx_type` (`equipment_type`),
  KEY `idx_quality` (`quality`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='装备配置表';

-- 玩家装备背包表
CREATE TABLE `player_equipment_inventory` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT,
  `player_id` BIGINT UNSIGNED NOT NULL,
  `equipment_id` INT NOT NULL COMMENT '装备配置ID',
  `equipment_uuid` VARCHAR(36) NOT NULL COMMENT '装备唯一ID',
  `enhance_level` INT NOT NULL DEFAULT 0 COMMENT '强化等级',
  `star_level` INT NOT NULL DEFAULT 0 COMMENT '升星等级',
  `is_equipped` TINYINT NOT NULL DEFAULT 0 COMMENT '是否已装备',
  `equipped_char_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '装备的角色ID',
  
  -- 当前属性（基础+强化+升星）
  `current_attributes` JSON NOT NULL COMMENT '当前属性',
  
  -- 附魔/宝石
  `gems` JSON DEFAULT NULL COMMENT '镶嵌的宝石',
  `enchantments` JSON DEFAULT NULL COMMENT '附魔效果',
  
  `obtained_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '获得时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_uuid` (`equipment_uuid`),
  KEY `idx_player_id` (`player_id`),
  KEY `idx_equipment_id` (`equipment_id`),
  KEY `idx_equipped` (`is_equipped`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='玩家装备背包表';

-- 装备强化记录表
CREATE TABLE `equipment_enhance_logs` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT,
  `player_id` BIGINT UNSIGNED NOT NULL,
  `equipment_uuid` VARCHAR(36) NOT NULL,
  `from_level` INT NOT NULL COMMENT '强化前等级',
  `to_level` INT NOT NULL COMMENT '强化后等级',
  `is_success` TINYINT NOT NULL COMMENT '是否成功：0-失败 1-成功',
  `cost` INT NOT NULL COMMENT '消耗金币',
  `materials_used` JSON DEFAULT NULL COMMENT '消耗材料',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_player_id` (`player_id`),
  KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='装备强化记录表';
```

### 5.2 装备服务实现

```php
<?php
namespace App\Service\Game;

use Hyperf\Di\Annotation\Inject;
use Hyperf\DbConnection\Db;

class EquipmentService
{
    #[Inject]
    protected CharacterService $characterService;
    
    /**
     * 装备道具
     */
    public function equipItem(int $playerId, int $charId, string $equipmentUuid): array
    {
        // 1. 获取装备
        $equipment = $this->getPlayerEquipment($playerId, $equipmentUuid);
        
        if (!$equipment || $equipment['is_equipped']) {
            throw new \Exception('Equipment not found or already equipped');
        }
        
        // 2. 获取角色
        $character = $this->characterService->getCharacter($charId);
        
        if (!$character || $character['player_id'] != $playerId) {
            throw new \Exception('Invalid character');
        }
        
        // 3. 获取装备配置
        $equipmentConfig = $this->getEquipmentConfig($equipment['equipment_id']);
        
        // 4. 检查职业限制
        if ($equipmentConfig['required_class']) {
            $allowedClasses = explode(',', $equipmentConfig['required_class']);
            if (!in_array($character['char_class'], $allowedClasses)) {
                throw new \Exception('Class requirement not met');
            }
        }
        
        // 5. 检查等级限制
        if ($character['level'] < $equipmentConfig['required_level']) {
            throw new \Exception('Level requirement not met');
        }
        
        // 6. 卸载当前装备（如果有）
        $slot = $equipmentConfig['equipment_slot'];
        $slotField = $slot . '_id';
        $oldEquipmentId = $character[$slotField];
        
        if ($oldEquipmentId) {
            $this->unequipItem($playerId, $charId, $oldEquipmentId);
        }
        
        // 7. 装备新装备
        Db::beginTransaction();
        try {
            // 更新装备状态
            Db::table('player_equipment_inventory')
                ->where('equipment_uuid', $equipmentUuid)
                ->update([
                    'is_equipped' => 1,
                    'equipped_char_id' => $charId,
                ]);
            
            // 更新角色装备槽
            Db::table('game_characters')
                ->where('id', $charId)
                ->update([
                    $slotField => $equipment['id'],
                ]);
            
            // 重新计算角色属性
            $this->recalculateCharacterAttributes($charId);
            
            Db::commit();
        } catch (\Exception $e) {
            Db::rollBack();
            throw $e;
        }
        
        return $this->characterService->getCharacter($charId);
    }
    
    /**
     * 卸载装备
     */
    public function unequipItem(int $playerId, int $charId, int $equipmentId): void
    {
        $equipment = Db::table('player_equipment_inventory')
            ->where('id', $equipmentId)
            ->where('player_id', $playerId)
            ->first();
        
        if (!$equipment) {
            throw new \Exception('Equipment not found');
        }
        
        // 更新装备状态
        Db::table('player_equipment_inventory')
            ->where('id', $equipmentId)
            ->update([
                'is_equipped' => 0,
                'equipped_char_id' => null,
            ]);
        
        // 清除角色装备槽
        $equipmentConfig = $this->getEquipmentConfig($equipment->equipment_id);
        $slotField = $equipmentConfig['equipment_slot'] . '_id';
        
        Db::table('game_characters')
            ->where('id', $charId)
            ->update([
                $slotField => null,
            ]);
        
        // 重新计算角色属性
        $this->recalculateCharacterAttributes($charId);
    }
    
    /**
     * 强化装备
     */
    public function enhanceEquipment(int $playerId, string $equipmentUuid): array
    {
        $equipment = $this->getPlayerEquipment($playerId, $equipmentUuid);
        
        if (!$equipment) {
            throw new \Exception('Equipment not found');
        }
        
        $equipmentConfig = $this->getEquipmentConfig($equipment['equipment_id']);
        $currentLevel = $equipment['enhance_level'];
        
        // 检查是否达到最大强化等级
        if ($currentLevel >= $equipmentConfig['max_enhance_level']) {
            throw new \Exception('Equipment is already at max enhance level');
        }
        
        // 计算强化费用
        $cost = $this->calculateEnhanceCost($equipmentConfig, $currentLevel);
        
        // 检查金币
        if (!$this->hasEnoughCoins($playerId, $cost)) {
            throw new \Exception('Not enough coins');
        }
        
        // 计算成功率
        $successRate = $this->calculateEnhanceSuccessRate($currentLevel);
        
        // 强化判定
        $isSuccess = mt_rand(1, 100) <= $successRate;
        
        Db::beginTransaction();
        try {
            // 扣除金币
            $this->consumeCoins($playerId, $cost);
            
            $newLevel = $currentLevel;
            
            if ($isSuccess) {
                // 强化成功
                $newLevel = $currentLevel + 1;
                
                // 更新装备等级和属性
                $newAttributes = $this->calculateEnhancedAttributes($equipmentConfig, $newLevel);
                
                Db::table('player_equipment_inventory')
                    ->where('equipment_uuid', $equipmentUuid)
                    ->update([
                        'enhance_level' => $newLevel,
                        'current_attributes' => json_encode($newAttributes),
                    ]);
                
                // 如果装备中，更新角色属性
                if ($equipment['is_equipped']) {
                    $this->recalculateCharacterAttributes($equipment['equipped_char_id']);
                }
            } else {
                // 强化失败（装备不会降级，但可能有惩罚机制）
            }
            
            // 记录日志
            Db::table('equipment_enhance_logs')->insert([
                'player_id' => $playerId,
                'equipment_uuid' => $equipmentUuid,
                'from_level' => $currentLevel,
                'to_level' => $newLevel,
                'is_success' => $isSuccess ? 1 : 0,
                'cost' => $cost,
            ]);
            
            Db::commit();
        } catch (\Exception $e) {
            Db::rollBack();
            throw $e;
        }
        
        return [
            'success' => $isSuccess,
            'old_level' => $currentLevel,
            'new_level' => $newLevel,
            'equipment' => $this->getPlayerEquipment($playerId, $equipmentUuid),
        ];
    }
    
    /**
     * 计算强化后的属性
     */
    protected function calculateEnhancedAttributes(array $equipmentConfig, int $enhanceLevel): array
    {
        $baseAttributes = [
            'attack' => $equipmentConfig['attack'],
            'defense' => $equipmentConfig['defense'],
            'magic_attack' => $equipmentConfig['magic_attack'],
            'magic_defense' => $equipmentConfig['magic_defense'],
            'hp' => $equipmentConfig['hp'],
            'mp' => $equipmentConfig['mp'],
            'speed' => $equipmentConfig['speed'],
            'critical_rate' => $equipmentConfig['critical_rate'],
            'critical_damage' => $equipmentConfig['critical_damage'],
            'dodge_rate' => $equipmentConfig['dodge_rate'],
            'hit_rate' => $equipmentConfig['hit_rate'],
        ];
        
        // 每级强化增加基础属性的10%
        $enhanceRatio = 1 + ($enhanceLevel * 0.1);
        
        foreach ($baseAttributes as $attr => &$value) {
            $value = (int)($value * $enhanceRatio);
        }
        
        return $baseAttributes;
    }
    
    /**
     * 计算强化费用
     */
    protected function calculateEnhanceCost(array $equipmentConfig, int $currentLevel): int
    {
        // 费用随等级指数增长
        return $equipmentConfig['enhance_base_cost'] * pow(1.5, $currentLevel);
    }
    
    /**
     * 计算强化成功率
     */
    protected function calculateEnhanceSuccessRate(int $currentLevel): int
    {
        // 等级越高，成功率越低
        $baseRate = 100;
        $decreasePerLevel = 5;
        
        return max(10, $baseRate - ($currentLevel * $decreasePerLevel));
    }
    
    /**
     * 重新计算角色属性
     */
    protected function recalculateCharacterAttributes(int $charId): void
    {
        $character = Db::table('game_characters')->where('id', $charId)->first();
        
        if (!$character) {
            return;
        }
        
        // 获取所有装备的属性加成
        $equipmentBonus = [
            'attack' => 0,
            'defense' => 0,
            'magic_attack' => 0,
            'magic_defense' => 0,
            'hp_max' => 0,
            'mp_max' => 0,
            'speed' => 0,
            'critical_rate' => 0,
            'critical_damage' => 0,
            'dodge_rate' => 0,
            'hit_rate' => 0,
        ];
        
        $equipmentSlots = ['weapon_id', 'armor_id', 'helmet_id', 'boots_id', 'accessory1_id', 'accessory2_id'];
        
        foreach ($equipmentSlots as $slot) {
            $equipmentId = $character->$slot;
            
            if ($equipmentId) {
                $equipment = Db::table('player_equipment_inventory')->where('id', $equipmentId)->first();
                
                if ($equipment) {
                    $attributes = json_decode($equipment->current_attributes, true);
                    
                    foreach ($attributes as $attr => $value) {
                        if (isset($equipmentBonus[$attr])) {
                            $equipmentBonus[$attr] += $value;
                        }
                    }
                }
            }
        }
        
        // 获取职业配置
        $classConfig = $this->characterService->getClassConfig($character->char_class);
        
        // 计算最终属性（基础 + 成长 + 属性点 + 装备）
        $finalAttributes = $this->characterService->calculateAttributesForLevel(
            (array)$character,
            $classConfig,
            $character->level
        );
        
        // 加上装备加成
        foreach ($equipmentBonus as $attr => $bonus) {
            if (isset($finalAttributes[$attr])) {
                $finalAttributes[$attr] += $bonus;
            }
        }
        
        // 更新角色属性
        Db::table('game_characters')->where('id', $charId)->update($finalAttributes);
    }
}
```

---

## 六、技能系统设计

### 6.1 技能数据库设计

```sql
-- 技能配置表（静态数据）
CREATE TABLE `skill_configs` (
  `id` INT UNSIGNED AUTO_INCREMENT,
  `skill_id` INT NOT NULL COMMENT '技能ID',
  `skill_name` VARCHAR(100) NOT NULL COMMENT '技能名称',
  `skill_type` TINYINT NOT NULL COMMENT '类型：1-主动 2-被动 3-光环',
  `skill_class` VARCHAR(50) DEFAULT NULL COMMENT '职业限制',
  `target_type` TINYINT NOT NULL COMMENT '目标：1-单体 2-群体 3-自身 4-友方',
  `damage_type` TINYINT NOT NULL COMMENT '伤害类型：1-物理 2-魔法 3-真实',
  
  `required_level` INT NOT NULL DEFAULT 1 COMMENT '学习等级',
  `max_skill_level` INT NOT NULL DEFAULT 10 COMMENT '最大技能等级',
  
  -- 技能效果
  `damage_ratio` DECIMAL(5,2) NOT NULL DEFAULT 0.00 COMMENT '伤害倍率',
  `damage_fixed` INT NOT NULL DEFAULT 0 COMMENT '固定伤害',
  `heal_ratio` DECIMAL(5,2) NOT NULL DEFAULT 0.00 COMMENT '治疗倍率',
  `heal_fixed` INT NOT NULL DEFAULT 0 COMMENT '固定治疗',
  
  -- 消耗
  `mp_cost` INT NOT NULL DEFAULT 0 COMMENT 'MP消耗',
  `cooldown` INT NOT NULL DEFAULT 0 COMMENT '冷却时间（回合）',
  
  -- 特殊效果
  `effects` JSON DEFAULT NULL COMMENT '特殊效果（buff/debuff等）',
  
  `description` TEXT COMMENT '技能描述',
  `icon_url` VARCHAR(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_skill_id` (`skill_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='技能配置表';

-- 玩家技能表
CREATE TABLE `player_skills` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT,
  `player_id` BIGINT UNSIGNED NOT NULL,
  `char_id` BIGINT UNSIGNED NOT NULL,
  `skill_id` INT NOT NULL COMMENT '技能配置ID',
  `skill_level` INT NOT NULL DEFAULT 1 COMMENT '技能等级',
  `is_equipped` TINYINT NOT NULL DEFAULT 0 COMMENT '是否装备到技能栏',
  `skill_slot` TINYINT DEFAULT NULL COMMENT '技能槽位：1-4',
  `learned_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '学习时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_char_skill` (`char_id`, `skill_id`),
  KEY `idx_player_id` (`player_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='玩家技能表';
```

### 6.2 技能服务实现

```php
<?php
namespace App\Service\Game;

class SkillService
{
    /**
     * 学习技能
     */
    public function learnSkill(int $playerId, int $charId, int $skillId): array
    {
        // 获取技能配置
        $skillConfig = $this->getSkillConfig($skillId);
        
        if (!$skillConfig) {
            throw new \Exception('Skill not found');
        }
        
        // 获取角色
        $character = $this->characterService->getCharacter($charId);
        
        if (!$character || $character['player_id'] != $playerId) {
            throw new \Exception('Invalid character');
        }
        
        // 检查职业限制
        if ($skillConfig['skill_class'] && $character['char_class'] != $skillConfig['skill_class']) {
            throw new \Exception('Class requirement not met');
        }
        
        // 检查等级要求
        if ($character['level'] < $skillConfig['required_level']) {
            throw new \Exception('Level requirement not met');
        }
        
        // 检查是否已学习
        $existingSkill = Db::table('player_skills')
            ->where('char_id', $charId)
            ->where('skill_id', $skillId)
            ->first();
        
        if ($existingSkill) {
            throw new \Exception('Skill already learned');
        }
        
        // 学习技能
        $skillData = [
            'player_id' => $playerId,
            'char_id' => $charId,
            'skill_id' => $skillId,
            'skill_level' => 1,
        ];
        
        $id = Db::table('player_skills')->insertGetId($skillData);
        
        return Db::table('player_skills')->where('id', $id)->first();
    }
    
    /**
     * 升级技能
     */
    public function upgradeSkill(int $playerId, int $charId, int $skillId): array
    {
        $skill = Db::table('player_skills')
            ->where('char_id', $charId)
            ->where('skill_id', $skillId)
            ->first();
        
        if (!$skill) {
            throw new \Exception('Skill not learned');
        }
        
        $skillConfig = $this->getSkillConfig($skillId);
        
        // 检查是否达到最大等级
        if ($skill->skill_level >= $skillConfig['max_skill_level']) {
            throw new \Exception('Skill is already at max level');
        }
        
        // 计算升级费用
        $cost = $this->calculateSkillUpgradeCost($skill->skill_level);
        
        // 检查金币
        if (!$this->hasEnoughCoins($playerId, $cost)) {
            throw new \Exception('Not enough coins');
        }
        
        // 扣除金币
        $this->consumeCoins($playerId, $cost);
        
        // 升级技能
        Db::table('player_skills')
            ->where('id', $skill->id)
            ->update([
                'skill_level' => $skill->skill_level + 1,
            ]);
        
        return Db::table('player_skills')->where('id', $skill->id)->first();
    }
    
    /**
     * 使用技能（战斗中）
     */
    public function useSkill(array &$battleState, array $caster, array $target, int $skillId): array
    {
        $skillConfig = $this->getSkillConfig($skillId);
        
        if (!$skillConfig) {
            throw new \Exception('Skill not found');
        }
        
        // 检查MP
        if ($caster['mp'] < $skillConfig['mp_cost']) {
            throw new \Exception('Not enough MP');
        }
        
        // 扣除MP
        $caster['mp'] -= $skillConfig['mp_cost'];
        
        $result = [
            'skill_id' => $skillId,
            'skill_name' => $skillConfig['skill_name'],
            'caster' => $caster,
            'target' => $target,
        ];
        
        // 执行技能效果
        switch ($skillConfig['skill_type']) {
            case 1: // 主动攻击技能
                $result = array_merge($result, $this->executeAttackSkill($battleState, $caster, $target, $skillConfig));
                break;
                
            case 2: // 被动技能（自动触发）
                break;
                
            case 3: // 光环技能
                $result = array_merge($result, $this->executeAuraSkill($battleState, $caster, $skillConfig));
                break;
        }
        
        return $result;
    }
    
    /**
     * 执行攻击技能
     */
    protected function executeAttackSkill(array &$battleState, array $caster, array $target, array $skillConfig): array
    {
        // 计算技能伤害
        $baseDamage = $skillConfig['damage_type'] == 1
            ? $caster['attack']
            : $caster['magic_attack'];
        
        $skillDamage = ($baseDamage * $skillConfig['damage_ratio']) + $skillConfig['damage_fixed'];
        
        // 考虑防御
        if ($skillConfig['damage_type'] == 1) {
            $skillDamage -= $target['defense'] * 0.5;
        } else {
            $skillDamage -= $target['magic_defense'] * 0.5;
        }
        
        $skillDamage = max($skillDamage, $baseDamage * 0.1);
        
        // 造成伤害
        $this->battleService->dealDamage($battleState, $target['id'], $skillDamage);
        
        // 应用特殊效果（buff/debuff）
        $effects = json_decode($skillConfig['effects'], true) ?? [];
        
        foreach ($effects as $effect) {
            $this->applyEffect($battleState, $target['id'], $effect);
        }
        
        return [
            'damage' => (int)$skillDamage,
            'target_hp' => $target['hp'],
            'effects_applied' => $effects,
        ];
    }
}
```

---

## 七、成长系统设计

### 7.1 成就系统

```sql
-- 成就配置表
CREATE TABLE `achievement_configs` (
  `id` INT UNSIGNED AUTO_INCREMENT,
  `achievement_id` INT NOT NULL,
  `achievement_name` VARCHAR(100) NOT NULL,
  `category` VARCHAR(50) NOT NULL COMMENT '分类：level, battle, collection, social',
  `condition_type` VARCHAR(50) NOT NULL COMMENT '完成条件类型',
  `condition_value` INT NOT NULL COMMENT '条件值',
  `rewards` JSON NOT NULL COMMENT '奖励',
  `points` INT NOT NULL DEFAULT 10 COMMENT '成就点数',
  `icon_url` VARCHAR(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_achievement_id` (`achievement_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='成就配置表';

-- 玩家成就表
CREATE TABLE `player_achievements` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT,
  `player_id` BIGINT UNSIGNED NOT NULL,
  `achievement_id` INT NOT NULL,
  `progress` INT NOT NULL DEFAULT 0 COMMENT '当前进度',
  `is_completed` TINYINT NOT NULL DEFAULT 0 COMMENT '是否完成',
  `is_claimed` TINYINT NOT NULL DEFAULT 0 COMMENT '是否领取奖励',
  `completed_at` DATETIME DEFAULT NULL,
  `claimed_at` DATETIME DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_player_achievement` (`player_id`, `achievement_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='玩家成就表';
```

### 7.2 每日任务系统

```sql
-- 每日任务配置表
CREATE TABLE `daily_quest_configs` (
  `id` INT UNSIGNED AUTO_INCREMENT,
  `quest_id` INT NOT NULL,
  `quest_name` VARCHAR(100) NOT NULL,
  `quest_type` VARCHAR(50) NOT NULL COMMENT '任务类型：stage_clear, battle_win, login',
  `target_count` INT NOT NULL COMMENT '目标次数',
  `rewards` JSON NOT NULL,
  `active_points` INT NOT NULL DEFAULT 10 COMMENT '活跃度点数',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_quest_id` (`quest_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='每日任务配置表';

-- 玩家每日任务表
CREATE TABLE `player_daily_quests` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT,
  `player_id` BIGINT UNSIGNED NOT NULL,
  `quest_id` INT NOT NULL,
  `quest_date` DATE NOT NULL COMMENT '任务日期',
  `progress` INT NOT NULL DEFAULT 0,
  `is_completed` TINYINT NOT NULL DEFAULT 0,
  `is_claimed` TINYINT NOT NULL DEFAULT 0,
  `completed_at` DATETIME DEFAULT NULL,
  `claimed_at` DATETIME DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_player_quest_date` (`player_id`, `quest_id`, `quest_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='玩家每日任务表';
```

---

## 八、数值策划

### 8.1 等级成长曲线

```php
/**
 * 经验成长曲线
 */
class LevelCurve
{
    /**
     * 计算升级所需经验（指数增长）
     */
    public static function calculateExpForLevel(int $level): int
    {
        // 公式：EXP = 基础值 × (等级 ^ 指数)
        $baseExp = 100;
        $exponent = 1.5;
        
        return (int)($baseExp * pow($level, $exponent));
    }
    
    /**
     * 累计经验（1级到N级总共需要多少经验）
     */
    public static function calculateTotalExp(int $level): int
    {
        $total = 0;
        for ($i = 1; $i < $level; $i++) {
            $total += self::calculateExpForLevel($i);
        }
        return $total;
    }
}

/**
 * 示例数据：
 * 1级 → 2级：100 EXP
 * 2级 → 3级：283 EXP
 * 3级 → 4级：520 EXP
 * 10级 → 11级：3162 EXP
 * 50级 → 51级：35355 EXP
 */
```

### 8.2 属性成长公式

```php
/**
 * 属性成长公式
 */
class AttributeGrowth
{
    /**
     * 战士职业属性成长
     */
    public static function warriorGrowth(int $level): array
    {
        return [
            'hp_max' => 100 + (50 * $level),       // 每级+50
            'mp_max' => 50 + (10 * $level),        // 每级+10
            'attack' => 10 + (5 * $level),         // 每级+5
            'defense' => 5 + (3 * $level),         // 每级+3
            'magic_attack' => 5 + (1 * $level),    // 每级+1
            'magic_defense' => 3 + (2 * $level),   // 每级+2
            'speed' => 10 + (0.5 * $level),        // 每级+0.5
        ];
    }
    
    /**
     * 法师职业属性成长
     */
    public static function mageGrowth(int $level): array
    {
        return [
            'hp_max' => 80 + (30 * $level),        // 每级+30
            'mp_max' => 100 + (20 * $level),       // 每级+20
            'attack' => 5 + (1 * $level),          // 每级+1
            'defense' => 3 + (2 * $level),         // 每级+2
            'magic_attack' => 15 + (7 * $level),   // 每级+7
            'magic_defense' => 5 + (3 * $level),   // 每级+3
            'speed' => 8 + (0.3 * $level),         // 每级+0.3
        ];
    }
}
```

### 8.3 战斗力计算公式

```php
/**
 * 战斗力计算
 */
class CombatPowerCalculator
{
    /**
     * 综合战斗力计算
     */
    public static function calculate(array $character): int
    {
        $power = 0;
        
        // 基础属性权重
        $power += $character['hp_max'] * 0.5;
        $power += $character['mp_max'] * 0.3;
        $power += $character['attack'] * 10;
        $power += $character['defense'] * 8;
        $power += $character['magic_attack'] * 10;
        $power += $character['magic_defense'] * 8;
        $power += $character['speed'] * 5;
        
        // 百分比属性权重
        $power += $character['critical_rate'] * 20;
        $power += ($character['critical_damage'] - 100) * 10;
        $power += $character['dodge_rate'] * 20;
        $power += ($character['hit_rate'] - 50) * 5;
        
        // 等级加成
        $power += $character['level'] * 100;
        
        return (int)$power;
    }
}
```

### 8.4 掉落概率设计

```php
/**
 * 掉落系统
 */
class DropSystem
{
    /**
     * 掉落配置
     */
    protected array $dropConfig = [
        'common' => [
            'quality' => 1,
            'drop_rate' => 60.00,  // 60%
        ],
        'uncommon' => [
            'quality' => 2,
            'drop_rate' => 25.00,  // 25%
        ],
        'rare' => [
            'quality' => 3,
            'drop_rate' => 10.00,  // 10%
        ],
        'epic' => [
            'quality' => 4,
            'drop_rate' => 4.00,   // 4%
        ],
        'legendary' => [
            'quality' => 5,
            'drop_rate' => 0.90,   // 0.9%
        ],
        'mythic' => [
            'quality' => 6,
            'drop_rate' => 0.10,   // 0.1%
        ],
    ];
    
    /**
     * 随机掉落
     */
    public function randomDrop(): string
    {
        $rand = mt_rand(1, 10000) / 100; // 0.01 - 100.00
        $accumulated = 0;
        
        foreach ($this->dropConfig as $rarity => $config) {
            $accumulated += $config['drop_rate'];
            if ($rand <= $accumulated) {
                return $rarity;
            }
        }
        
        return 'common';
    }
    
    /**
     * 保底机制（10连必出紫色以上）
     */
    public function guaranteedDrop(int $drawCount): string
    {
        if ($drawCount >= 10) {
            // 10连保底紫色或以上
            $rand = mt_rand(1, 100);
            if ($rand <= 80) {
                return 'epic';
            } else if ($rand <= 95) {
                return 'legendary';
            } else {
                return 'mythic';
            }
        }
        
        return $this->randomDrop();
    }
}
```

---

## 九、完整功能清单

### 9.1 核心功能模块

```
✅ 角色系统
  - 角色创建（职业选择）
  - 角色升级（经验获取）
  - 属性点分配
  - 战力计算

✅ 关卡系统
  - 关卡解锁机制
  - 关卡难度分级
  - 三星评价系统
  - 首通奖励

✅ 战斗系统
  - 回合制战斗
  - 伤害计算
  - 技能释放
  - AI敌人

✅ 装备系统
  - 装备穿戴/卸载
  - 装备强化
  - 装备升星
  - 宝石镶嵌

✅ 技能系统
  - 技能学习
  - 技能升级
  - 技能搭配
  - 技能冷却

✅ 成长系统
  - 成就系统
  - 每日任务
  - 活跃度奖励
  - 签到奖励

✅ 社交系统
  - 好友系统
  - 公会系统
  - 聊天系统
  - 排行榜
```

### 9.2 运营功能

```
✅ 商城系统
  - 道具购买
  - 礼包系统
  - 充值系统

✅ 活动系统
  - 限时活动
  - 节日活动
  - 签到活动

✅ 邮件系统
  - 系统邮件
  - 奖励发放

✅ 公告系统
  - 游戏公告
  - 维护通知
```

---

## 总结

### 开发优先级

1. **第一阶段（核心玩法）**
   - 角色系统
   - 关卡系统
   - 战斗系统

2. **第二阶段（深度玩法）**
   - 装备系统
   - 技能系统
   - 成长系统

3. **第三阶段（社交运营）**
   - 社交系统
   - 商城系统
   - 活动系统

### 技术要点

1. **数据结构设计**：合理的数据库表设计，支持灵活扩展
2. **数值平衡**：精心设计的成长曲线和战斗公式
3. **性能优化**：缓存策略、协程并发、批量查询
4. **防作弊**：服务端校验、日志记录、异常检测

### 运营建议

1. **新手引导**：流畅的教学流程
2. **留存机制**：每日任务、签到奖励
3. **付费点设计**：不影响平衡的付费内容
4. **持续更新**：定期新增关卡、角色、装备

---

**文档完成！涵盖了 RPG 闯关游戏的完整设计方案！**


