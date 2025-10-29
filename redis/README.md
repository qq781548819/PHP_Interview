# Redis 学习指南

> 全面的 Redis 学习资料，从基础到进阶

## 📚 目录结构

```
redis/
├── README.md                    # 本文件
├── 01-Redis基础.md              # Redis 基础知识
├── 02-Redis进阶.md              # Redis 进阶特性
├── 03-Lua脚本编程.md            # Lua 语言核心
├── 04-Redis实战.md              # 实战案例
└── 05-题库.md               # Redis 题
```

## 🎯 学习路径

### 第一阶段：基础入门（2-3天）
- [ ] Redis 简介和安装
- [ ] 五种基本数据类型
- [ ] 基本命令操作
- [ ] 持久化机制（RDB、AOF）
- [ ] 事务和 Pipeline

### 第二阶段：进阶特性（3-4天）
- [ ] 发布订阅
- [ ] Stream 数据流
- [ ] HyperLogLog、Geo
- [ ] 集群和主从复制
- [ ] 哨兵模式
- [ ] 分片集群

### 第三阶段：Lua 编程（2天）
- [ ] Lua 基础语法
- [ ] Redis 中的 Lua
- [ ] 常用 Lua 脚本
- [ ] 原子操作实现

### 第四阶段：实战应用（3天）
- [ ] 缓存设计模式
- [ ] 分布式锁
- [ ] 限流算法
- [ ] 延时队列
- [ ] 排行榜系统

## 📖 核心知识点

### Redis 五种数据类型
- **String**：字符串，最基本的类型
- **Hash**：哈希表，存储对象
- **List**：列表，消息队列
- **Set**：集合，去重
- **Sorted Set**：有序集合，排行榜

### Redis 三大特性
- **高性能**：单线程 + IO 多路复用
- **持久化**：RDB + AOF
- **高可用**：主从复制 + 哨兵 + 集群

### Redis 核心原理
- **单线程模型**：为什么快？
- **内存管理**：过期策略、淘汰策略
- **持久化机制**：RDB vs AOF
- **主从复制**：全量同步 + 增量同步
- **哨兵机制**：故障检测 + 自动切换
- **集群分片**：一致性哈希 + 槽位

## 🔥 高频题

### 基础题
1. Redis 为什么快？
2. Redis 的数据类型有哪些？
3. Redis 持久化方式有哪些？
4. Redis 过期键删除策略？
5. Redis 内存淘汰策略？

### 进阶题
6. Redis 单线程为什么还这么快？
7. Redis 如何实现分布式锁？
8. Redis 主从复制原理？
9. Redis 哨兵机制？
10. Redis 集群如何分片？

### 实战题
11. 如何解决缓存穿透、击穿、雪崩？
12. 如何用 Redis 实现限流？
13. 如何用 Redis 实现延时队列？
14. 如何用 Redis 实现排行榜？
15. 大 key 问题如何解决？

## 🚀 快速开始

### 安装 Redis
```bash
# Docker 安装（推荐）
docker run -d --name redis -p 6379:6379 redis:latest

# 连接 Redis
redis-cli

# 测试
> PING
PONG
```

### 基本操作
```bash
# String
SET name "Redis"
GET name

# Hash
HSET user:1 name "Alice" age 25
HGETALL user:1

# List
LPUSH tasks "task1" "task2"
LRANGE tasks 0 -1

# Set
SADD tags "redis" "cache" "nosql"
SMEMBERS tags

# Sorted Set
ZADD leaderboard 100 "player1" 90 "player2"
ZREVRANGE leaderboard 0 9 WITHSCORES
```

## 📊 性能数据

### 基准测试
```
QPS: 10万+
延迟: < 1ms
内存: 1GB 可存储约 100 万个键
持久化: RDB 数秒，AOF 实时
```

### 使用场景
- **缓存**：热点数据缓存（90%）
- **会话**：Session 存储
- **队列**：消息队列、任务队列
- **计数**：点赞数、浏览量
- **排行**：游戏排行榜、热搜
- **限流**：接口限流、防刷
- **锁**：分布式锁

## 💡 学习建议

### 官方资源
- **官方文档**：https://redis.io/documentation
- **中文文档**：http://redis.cn/
- **命令参考**：https://redis.io/commands
- **Try Redis**：https://try.redis.io/

### 推荐书籍
- 《Redis 设计与实现》- 黄健宏
- 《Redis 深度历险》- 钱文品
- 《Redis 实战》- Josiah L. Carlson

### 实践建议
- **动手实验**：每个命令都要亲自试一遍
- **阅读源码**：理解底层实现
- **性能测试**：使用 redis-benchmark
- **监控实践**：使用 Redis INFO 命令
- **问题排查**：slowlog、内存分析

## 🎓 学习目标

### 初级（掌握）
- ✅ 熟悉五种数据类型
- ✅ 掌握常用命令
- ✅ 理解持久化机制
- ✅ 会使用基本的缓存策略

### 中级（精通）
- ✅ 理解 Redis 单线程模型
- ✅ 掌握主从复制和哨兵
- ✅ 会编写 Lua 脚本
- ✅ 能解决常见问题（缓存穿透等）

### 高级（专家）
- ✅ 深入理解 Redis 内部实现
- ✅ 掌握集群架构设计
- ✅ 能进行性能调优
- ✅ 能设计高可用方案

## 📌 注意事项

### 常见误区
1. ❌ Redis 不适合存储大量数据（应该用于热点数据）
2. ❌ Redis 是万能的（不同场景选择不同工具）
3. ❌ 不需要考虑内存（要关注内存使用）
4. ❌ 缓存永不过期（要设置合理的过期时间）

### 最佳实践
1. ✅ 使用连接池
2. ✅ 设置合理的超时时间
3. ✅ 避免大 key
4. ✅ 使用 Pipeline 批量操作
5. ✅ 监控内存和性能

## 🔧 工具推荐

### 客户端工具
- **redis-cli**：官方命令行工具
- **RedisInsight**：官方 GUI 工具
- **Another Redis Desktop Manager**：开源桌面客户端

### 监控工具
- **Redis INFO**：内置监控命令
- **redis-stat**：实时监控
- **Prometheus + Grafana**：监控告警

### 性能工具
- **redis-benchmark**：性能测试
- **redis-rdb-tools**：RDB 分析
- **redis-faina**：slowlog 分析

## 📅 更新日志

- **2025-10-23**：创建 Redis 学习指南
- 新增基础、进阶、Lua 文档
- 完善题库

---

**开始学习吧！** 🚀

