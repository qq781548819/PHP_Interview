# Hyperf SaaS 系统架构设计方案

> 基于 Hyperf 协程框架的企业级多租户 SaaS 系统完整设计方案

---

## 目录

- [一、设计规范与原则](#一设计规范与原则)
- [二、SaaS 系统核心概念](#二saas-系统核心概念)
- [三、系统架构设计](#三系统架构设计)
- [四、数据库设计](#四数据库设计)
- [五、核心功能实现](#五核心功能实现)
- [六、代码示例](#六代码示例)
- [七、部署方案](#七部署方案)

---

## 一、设计规范与原则

### 1.1 数据库设计规范

#### 字段类型规范
- ✅ **日期时间**：统一使用 `datetime` 类型，不使用 `timestamp`
- ✅ **状态字段**：统一使用 `tinyint` 数字类型，禁止使用 `ENUM`
- ✅ **状态说明**：在注释中明确说明状态数字对应含义
- ✅ **主键**：统一使用 `bigint unsigned auto_increment`
- ✅ **字符集**：统一使用 `utf8mb4`
- ✅ **租户ID**：所有业务表必须包含 `tenant_id` 字段

#### 状态码设计示例
```sql
-- ✅ 正确示例
`status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：0-禁用 1-启用 2-删除'
`tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID'

-- ❌ 错误示例
`status` ENUM('active', 'inactive') DEFAULT 'active'
```

### 1.2 代码架构规范

#### 分层架构
```
Controller (控制器层)
    ↓ 调用
Service (业务逻辑层)
    ↓ 调用
Dao (数据访问层)
    ↓ 调用
Model (模型层)
```

#### 层级职责
- **Controller**：接收请求、参数验证、返回响应
- **Service**：业务逻辑处理、事务控制、租户隔离
- **Dao**：数据库操作封装、SQL 组装、自动添加租户过滤
- **Model**：数据模型定义、关联关系

#### SaaS 特殊规范
- **租户隔离**：所有数据查询必须自动添加 `tenant_id` 过滤
- **租户上下文**：使用协程上下文存储当前租户信息
- **权限控制**：基于 RBAC 模型，支持多租户权限隔离
- **配置隔离**：每个租户独立配置，支持自定义主题、功能开关

### 1.3 API 响应规范

#### 统一响应格式
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "list": [],
    "total": 100,
    "page": 1,
    "page_size": 20,
    "tenant_info": {
      "tenant_id": 1001,
      "tenant_name": "企业A"
    }
  }
}
```

### 1.4 命名规范

#### 变量命名
- ✅ **变量名**：使用小驼峰式 `$tenantId`, `$userList`
- ✅ **类名**：使用大驼峰式 `TenantService`, `UserDao`
- ✅ **常量**：使用全大写下划线 `DEFAULT_TENANT_ID`
- ✅ **数据库字段**：使用下划线 `tenant_id`, `created_at`
- ✅ **API 参数**：使用下划线 `tenant_id`, `page_size`

### 1.5 性能规范

#### 事务处理规范
```php
// ✅ 正确：先准备数据，再开启事务
$tenantData = $this->prepareTenantData($tenantId);
$emailContent = $this->generateEmail($tenantData);

Db::transaction(function () use ($tenantId, $tenantData) {
    $this->tenantDao->update($tenantId, $tenantData);
    $this->logDao->insert(['tenant_id' => $tenantId]);
});

// 事务完成后再执行 IO 操作
$this->emailService->send($emailContent);
```

#### 缓存规范
```php
// ✅ 租户数据缓存
$cacheKey = sprintf('tenant:%d:config', $tenantId);
$config = $this->cache->get($cacheKey, function () use ($tenantId) {
    return $this->tenantDao->getConfig($tenantId);
}, 3600);
```

---

## 二、SaaS 系统核心概念

### 2.1 什么是 SaaS？

**SaaS（Software as a Service，软件即服务）** 是一种软件交付模式，用户通过互联网访问软件，无需安装、维护和更新。

#### SaaS 核心特征
1. **多租户（Multi-Tenancy）**：一套系统服务多个客户（租户）
2. **数据隔离**：每个租户的数据互相隔离，确保安全性
3. **按需付费**：根据使用量、功能、用户数等灵活计费
4. **统一维护**：所有租户使用同一套代码，统一升级维护
5. **高可用性**：提供 99.9% 以上的服务可用性

### 2.2 多租户架构模式

#### 模式一：独立数据库（Database per Tenant）
```
优点：数据完全隔离，安全性高，易于迁移
缺点：成本高，维护复杂，资源利用率低

适用场景：大型企业客户，对数据安全要求极高
```

#### 模式二：共享数据库，独立Schema（Schema per Tenant）
```
优点：数据隔离，资源共享，成本适中
缺点：需要数据库支持Schema，维护较复杂

适用场景：中型企业客户，平衡安全与成本
```

#### 模式三：共享数据库，共享Schema（Shared Database, Shared Schema）⭐
```
优点：成本低，维护简单，资源利用率高
缺点：需要在应用层实现数据隔离

适用场景：中小型客户，本方案推荐模式
```

### 2.3 租户识别机制

#### 方式一：域名识别（推荐）
```
https://tenant-a.yourapp.com  → tenant_id = 1001
https://tenant-b.yourapp.com  → tenant_id = 1002
```

#### 方式二：子路径识别
```
https://yourapp.com/tenant-a  → tenant_id = 1001
https://yourapp.com/tenant-b  → tenant_id = 1002
```

#### 方式三：请求头识别
```
Headers:
  X-Tenant-Id: 1001
```

### 2.4 数据隔离原理

#### 应用层隔离（本方案采用）
```php
// 所有查询自动添加 tenant_id 过滤
SELECT * FROM users WHERE tenant_id = 1001 AND status = 1;

// 所有插入自动添加 tenant_id
INSERT INTO users (tenant_id, username, email) VALUES (1001, 'user1', 'user1@example.com');
```

#### 全局查询作用域
```php
// Model 层自动注入租户过滤
class User extends Model
{
    protected static function boot()
    {
        parent::boot();
        
        // 自动添加租户过滤
        static::addGlobalScope('tenant', function ($query) {
            $tenantId = Context::get('tenant_id');
            if ($tenantId) {
                $query->where('tenant_id', $tenantId);
            }
        });
    }
}
```

---

## 三、系统架构设计

### 3.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         外部访问层                                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │租户A域名  │  │租户B域名  │  │租户C域名  │  │  管理后台 │       │
│  │ tenant-a │  │ tenant-b │  │ tenant-c │  │  admin   │       │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘       │
└───────┼─────────────┼─────────────┼─────────────┼──────────────┘
        │             │             │             │
        └─────────────┴─────────────┴─────────────┘
                      │
                      ↓
┌─────────────────────────────────────────────────────────────────┐
│                      Nginx 反向代理                               │
│  - 域名路由（tenant-a.app.com → Backend）                        │
│  - SSL 终止                                                      │
│  - 负载均衡                                                       │
│  - 限流防护                                                       │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ↓
┌─────────────────────────────────────────────────────────────────┐
│                    Hyperf API Gateway                            │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  租户识别中间件 (TenantMiddleware)                         │   │
│  │  - 根据域名识别租户                                        │   │
│  │  - 将 tenant_id 存入协程上下文                            │   │
│  │  - 验证租户状态（是否过期、禁用）                          │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  认证授权中间件 (AuthMiddleware)                          │   │
│  │  - JWT Token 验证                                         │   │
│  │  - 用户权限校验                                           │   │
│  │  - 租户权限隔离                                           │   │
│  └──────────────────────────────────────────────────────────┘   │
└──────────────────────────┬──────────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ↓                  ↓                  ↓
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  Controller  │  │  Controller  │  │  Controller  │
│    租户管理   │  │    用户管理   │  │    订单管理   │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │
       ↓                 ↓                 ↓
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│   Service    │  │   Service    │  │   Service    │
│  业务逻辑层   │  │  业务逻辑层   │  │  业务逻辑层   │
│  - 租户隔离   │  │  - 权限控制   │  │  - 事务管理   │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │
       ↓                 ↓                 ↓
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│     Dao      │  │     Dao      │  │     Dao      │
│  数据访问层   │  │  数据访问层   │  │  数据访问层   │
│  自动添加     │  │  自动添加     │  │  自动添加     │
│  tenant_id   │  │  tenant_id   │  │  tenant_id   │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │
       └─────────────────┴─────────────────┘
                         │
                         ↓
┌─────────────────────────────────────────────────────────────────┐
│                      MySQL 数据库集群                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   主库 Master │  │  从库 Slave1 │  │  从库 Slave2 │          │
│  │   (写)       │  │   (读)       │  │   (读)       │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│                                                                  │
│  共享 Schema 模式：所有租户数据存储在同一数据库中                  │
│  通过 tenant_id 字段隔离                                          │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                       Redis 缓存集群                              │
│  - 租户配置缓存 (tenant:config:{tenant_id})                       │
│  - 用户Session缓存 (session:{user_id})                           │
│  - 权限缓存 (permission:{tenant_id}:{user_id})                   │
│  - 限流计数器 (rate_limit:{tenant_id}:{user_id})                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    消息队列 (异步任务)                             │
│  - 租户创建队列 (tenant.created)                                  │
│  - 数据导出队列 (data.export)                                     │
│  - 邮件发送队列 (email.send)                                      │
│  - 账单生成队列 (billing.generate)                                │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 目录结构

```
hyperf-saas/
├── app/
│   ├── Controller/
│   │   ├── Admin/              # 管理后台控制器
│   │   │   ├── TenantController.php        # 租户管理
│   │   │   ├── BillingController.php       # 计费管理
│   │   │   └── SystemController.php        # 系统管理
│   │   ├── Api/                # 租户API控制器
│   │   │   ├── UserController.php          # 用户管理
│   │   │   ├── ProductController.php       # 产品管理
│   │   │   └── OrderController.php         # 订单管理
│   │   └── Common/             # 公共控制器
│   │       └── AuthController.php          # 登录注册
│   │
│   ├── Service/
│   │   ├── Tenant/
│   │   │   ├── TenantService.php           # 租户业务逻辑
│   │   │   ├── TenantConfigService.php     # 租户配置
│   │   │   └── TenantBillingService.php    # 租户计费
│   │   ├── User/
│   │   │   ├── UserService.php             # 用户业务逻辑
│   │   │   └── RoleService.php             # 角色权限
│   │   └── Core/
│   │       ├── TenantContextService.php    # 租户上下文
│   │       └── DataIsolationService.php    # 数据隔离
│   │
│   ├── Dao/
│   │   ├── Tenant/
│   │   │   ├── TenantDao.php               # 租户数据访问
│   │   │   └── TenantConfigDao.php         # 配置数据访问
│   │   ├── User/
│   │   │   ├── UserDao.php                 # 用户数据访问
│   │   │   └── RoleDao.php                 # 角色数据访问
│   │   └── Base/
│   │       └── BaseDao.php                 # 基础Dao（自动租户过滤）
│   │
│   ├── Model/
│   │   ├── Tenant.php                      # 租户模型
│   │   ├── TenantConfig.php                # 租户配置模型
│   │   ├── User.php                        # 用户模型
│   │   ├── Role.php                        # 角色模型
│   │   └── Base/
│   │       └── TenantModel.php             # 基础模型（租户作用域）
│   │
│   ├── Middleware/
│   │   ├── TenantMiddleware.php            # 租户识别中间件
│   │   ├── AuthMiddleware.php              # 认证中间件
│   │   ├── PermissionMiddleware.php        # 权限中间件
│   │   └── RateLimitMiddleware.php         # 限流中间件
│   │
│   ├── Request/
│   │   ├── Tenant/
│   │   │   ├── CreateTenantRequest.php     # 创建租户请求验证
│   │   │   └── UpdateTenantRequest.php     # 更新租户请求验证
│   │   └── User/
│   │       ├── CreateUserRequest.php       # 创建用户请求验证
│   │       └── UpdateUserRequest.php       # 更新用户请求验证
│   │
│   ├── Constants/
│   │   ├── TenantStatus.php                # 租户状态常量
│   │   ├── BillingPlan.php                 # 计费套餐常量
│   │   └── ErrorCode.php                   # 错误码常量
│   │
│   ├── Exception/
│   │   ├── TenantException.php             # 租户异常
│   │   ├── PermissionException.php         # 权限异常
│   │   └── BillingException.php            # 计费异常
│   │
│   └── Listener/
│       ├── TenantCreatedListener.php       # 租户创建监听器
│       └── BillingListener.php             # 计费监听器
│
├── config/
│   ├── autoload/
│   │   ├── tenant.php                      # 租户配置
│   │   ├── billing.php                     # 计费配置
│   │   └── permissions.php                 # 权限配置
│   └── routes.php                          # 路由配置
│
├── migrations/                             # 数据库迁移文件
│   ├── 2024_01_01_000001_create_tenants_table.php
│   ├── 2024_01_01_000002_create_tenant_configs_table.php
│   ├── 2024_01_01_000003_create_users_table.php
│   └── ...
│
├── storage/
│   ├── tenant_{tenant_id}/                 # 租户独立存储目录
│   │   ├── uploads/                        # 上传文件
│   │   └── exports/                        # 导出文件
│   └── logs/
│       └── tenant_{tenant_id}/             # 租户日志
│
└── test/
    ├── Unit/                               # 单元测试
    └── Feature/                            # 功能测试
```

### 3.3 核心模块划分

#### 1. 租户管理模块（Tenant Management）
- **功能**：租户注册、激活、禁用、删除
- **组件**：TenantService, TenantDao, TenantController

#### 2. 租户识别模块（Tenant Resolution）
- **功能**：根据域名/请求头识别租户
- **组件**：TenantMiddleware, TenantContextService

#### 3. 数据隔离模块（Data Isolation）
- **功能**：自动为所有查询添加 tenant_id 过滤
- **组件**：BaseDao, TenantModel, DataIsolationService

#### 4. 权限管理模块（Permission Management）
- **功能**：基于 RBAC 的多租户权限控制
- **组件**：RoleService, PermissionMiddleware

#### 5. 计费管理模块（Billing Management）
- **功能**：租户套餐、用量统计、账单生成
- **组件**：BillingService, BillingController

#### 6. 配置管理模块（Configuration Management）
- **功能**：租户独立配置、主题、功能开关
- **组件**：TenantConfigService, TenantConfigDao

---

## 四、数据库设计

### 4.1 核心表结构

#### 1. 租户表（tenants）
```sql
CREATE TABLE `tenants` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT '租户ID',
  `name` VARCHAR(100) NOT NULL COMMENT '租户名称',
  `slug` VARCHAR(50) NOT NULL COMMENT '租户标识（用于子域名）',
  `domain` VARCHAR(255) DEFAULT NULL COMMENT '自定义域名',
  `plan` VARCHAR(50) NOT NULL DEFAULT 'basic' COMMENT '套餐类型：basic-基础版 professional-专业版 enterprise-企业版',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：0-禁用 1-启用 2-过期 3-删除',
  `expired_at` DATETIME DEFAULT NULL COMMENT '过期时间',
  `max_users` INT NOT NULL DEFAULT 10 COMMENT '最大用户数',
  `max_storage` BIGINT NOT NULL DEFAULT 1073741824 COMMENT '最大存储空间(字节)，默认1GB',
  `contact_name` VARCHAR(100) DEFAULT NULL COMMENT '联系人',
  `contact_email` VARCHAR(100) DEFAULT NULL COMMENT '联系邮箱',
  `contact_phone` VARCHAR(20) DEFAULT NULL COMMENT '联系电话',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_slug` (`slug`),
  UNIQUE KEY `uk_domain` (`domain`),
  KEY `idx_status` (`status`),
  KEY `idx_plan` (`plan`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='租户表';
```

#### 2. 租户配置表（tenant_configs）
```sql
CREATE TABLE `tenant_configs` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT '配置ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID',
  `config_key` VARCHAR(100) NOT NULL COMMENT '配置键',
  `config_value` TEXT COMMENT '配置值(JSON格式)',
  `config_type` VARCHAR(50) NOT NULL DEFAULT 'string' COMMENT '配置类型：string,number,boolean,json,array',
  `description` VARCHAR(255) DEFAULT NULL COMMENT '配置说明',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_key` (`tenant_id`, `config_key`),
  KEY `idx_tenant_id` (`tenant_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='租户配置表';
```

#### 3. 用户表（users）
```sql
CREATE TABLE `users` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT '用户ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID',
  `username` VARCHAR(50) NOT NULL COMMENT '用户名',
  `email` VARCHAR(100) NOT NULL COMMENT '邮箱',
  `mobile` VARCHAR(20) DEFAULT NULL COMMENT '手机号',
  `password` VARCHAR(255) NOT NULL COMMENT '密码',
  `real_name` VARCHAR(50) DEFAULT NULL COMMENT '真实姓名',
  `avatar` VARCHAR(255) DEFAULT NULL COMMENT '头像',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：0-禁用 1-启用',
  `is_admin` TINYINT NOT NULL DEFAULT 0 COMMENT '是否管理员：0-否 1-是',
  `last_login_at` DATETIME DEFAULT NULL COMMENT '最后登录时间',
  `last_login_ip` VARCHAR(50) DEFAULT NULL COMMENT '最后登录IP',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_username` (`tenant_id`, `username`),
  UNIQUE KEY `uk_tenant_email` (`tenant_id`, `email`),
  KEY `idx_tenant_id` (`tenant_id`),
  KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';
```

#### 4. 角色表（roles）
```sql
CREATE TABLE `roles` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT '角色ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID',
  `name` VARCHAR(50) NOT NULL COMMENT '角色名称',
  `slug` VARCHAR(50) NOT NULL COMMENT '角色标识',
  `description` VARCHAR(255) DEFAULT NULL COMMENT '角色描述',
  `is_system` TINYINT NOT NULL DEFAULT 0 COMMENT '是否系统角色：0-否 1-是',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：0-禁用 1-启用',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_slug` (`tenant_id`, `slug`),
  KEY `idx_tenant_id` (`tenant_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色表';
```

#### 5. 权限表（permissions）
```sql
CREATE TABLE `permissions` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT '权限ID',
  `name` VARCHAR(50) NOT NULL COMMENT '权限名称',
  `slug` VARCHAR(100) NOT NULL COMMENT '权限标识',
  `description` VARCHAR(255) DEFAULT NULL COMMENT '权限描述',
  `module` VARCHAR(50) NOT NULL COMMENT '所属模块',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_slug` (`slug`),
  KEY `idx_module` (`module`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='权限表（全局）';
```

#### 6. 角色权限关联表（role_permissions）
```sql
CREATE TABLE `role_permissions` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT 'ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID',
  `role_id` BIGINT UNSIGNED NOT NULL COMMENT '角色ID',
  `permission_id` BIGINT UNSIGNED NOT NULL COMMENT '权限ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_role_permission` (`tenant_id`, `role_id`, `permission_id`),
  KEY `idx_tenant_id` (`tenant_id`),
  KEY `idx_role_id` (`role_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='角色权限关联表';
```

#### 7. 用户角色关联表（user_roles）
```sql
CREATE TABLE `user_roles` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT 'ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID',
  `user_id` BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `role_id` BIGINT UNSIGNED NOT NULL COMMENT '角色ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_user_role` (`tenant_id`, `user_id`, `role_id`),
  KEY `idx_tenant_id` (`tenant_id`),
  KEY `idx_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户角色关联表';
```

#### 8. 计费记录表（billing_records）
```sql
CREATE TABLE `billing_records` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT '账单ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID',
  `billing_cycle` VARCHAR(20) NOT NULL COMMENT '账期：YYYY-MM',
  `plan` VARCHAR(50) NOT NULL COMMENT '套餐类型',
  `base_fee` DECIMAL(10,2) NOT NULL DEFAULT 0.00 COMMENT '基础费用（元）',
  `extra_user_fee` DECIMAL(10,2) NOT NULL DEFAULT 0.00 COMMENT '超额用户费用（元）',
  `extra_storage_fee` DECIMAL(10,2) NOT NULL DEFAULT 0.00 COMMENT '超额存储费用（元）',
  `total_fee` DECIMAL(10,2) NOT NULL DEFAULT 0.00 COMMENT '总费用（元）',
  `status` TINYINT NOT NULL DEFAULT 0 COMMENT '状态：0-未支付 1-已支付 2-已取消',
  `paid_at` DATETIME DEFAULT NULL COMMENT '支付时间',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_cycle` (`tenant_id`, `billing_cycle`),
  KEY `idx_tenant_id` (`tenant_id`),
  KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='计费记录表';
```

#### 9. 用量统计表（usage_statistics）
```sql
CREATE TABLE `usage_statistics` (
  `id` BIGINT UNSIGNED AUTO_INCREMENT COMMENT 'ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID',
  `stat_date` DATE NOT NULL COMMENT '统计日期',
  `user_count` INT NOT NULL DEFAULT 0 COMMENT '用户数量',
  `storage_bytes` BIGINT NOT NULL DEFAULT 0 COMMENT '存储使用量（字节）',
  `api_calls` BIGINT NOT NULL DEFAULT 0 COMMENT 'API调用次数',
  `active_users` INT NOT NULL DEFAULT 0 COMMENT '活跃用户数',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_date` (`tenant_id`, `stat_date`),
  KEY `idx_tenant_id` (`tenant_id`),
  KEY `idx_stat_date` (`stat_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用量统计表';
```

### 4.2 索引设计原则

1. **租户ID索引**：所有业务表必须为 `tenant_id` 建立索引
2. **联合索引**：常见查询条件组合建立联合索引，如 `(tenant_id, status)`
3. **唯一索引**：确保租户内数据唯一性，如 `(tenant_id, username)`
4. **覆盖索引**：高频查询字段建立覆盖索引，减少回表

### 4.3 分表分库策略

#### 数据增长预估
```
假设：
- 1000个租户
- 每个租户100个用户
- 每个用户1000条订单

总数据量：
- 用户表：1000 * 100 = 10万行
- 订单表：1000 * 100 * 1000 = 1亿行
```

#### 分表策略
```sql
-- 订单表按租户ID分表（1000个租户）
orders_0001  -- tenant_id % 100 = 1
orders_0002  -- tenant_id % 100 = 2
...
orders_0100  -- tenant_id % 100 = 0

-- 每张表存储约100万行订单数据
```

---

## 五、核心功能实现

### 5.1 租户识别中间件

```php
<?php
namespace App\Middleware;

use Hyperf\Context\Context;
use Hyperf\Di\Annotation\Inject;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Message\ServerRequestInterface;
use Psr\Http\Server\MiddlewareInterface;
use Psr\Http\Server\RequestHandlerInterface;
use App\Service\Tenant\TenantService;
use App\Exception\TenantException;

class TenantMiddleware implements MiddlewareInterface
{
    #[Inject]
    protected TenantService $tenantService;

    public function process(ServerRequestInterface $request, RequestHandlerInterface $handler): ResponseInterface
    {
        // 方式一：从域名识别租户
        $host = $request->getUri()->getHost();
        $tenantSlug = $this->extractTenantSlug($host);
        
        // 方式二：从请求头识别租户（备用方案）
        if (!$tenantSlug) {
            $tenantSlug = $request->getHeaderLine('X-Tenant-Id');
        }
        
        // 验证租户
        if (!$tenantSlug) {
            throw new TenantException('Tenant not found', 404);
        }
        
        // 获取租户信息
        $tenant = $this->tenantService->getTenantBySlug($tenantSlug);
        
        if (!$tenant) {
            throw new TenantException('Invalid tenant', 404);
        }
        
        // 检查租户状态
        if ($tenant['status'] != 1) {
            throw new TenantException('Tenant is disabled or expired', 403);
        }
        
        // 将租户信息存入协程上下文
        Context::set('tenant_id', $tenant['id']);
        Context::set('tenant', $tenant);
        
        // 继续处理请求
        return $handler->handle($request);
    }
    
    /**
     * 从域名中提取租户标识
     * tenant-a.app.com -> tenant-a
     */
    private function extractTenantSlug(string $host): ?string
    {
        // 匹配子域名模式
        if (preg_match('/^([a-z0-9-]+)\.app\.com$/', $host, $matches)) {
            return $matches[1];
        }
        
        // 检查是否为自定义域名
        $tenant = $this->tenantService->getTenantByDomain($host);
        if ($tenant) {
            return $tenant['slug'];
        }
        
        return null;
    }
}
```

### 5.2 基础 Dao（自动租户过滤）

```php
<?php
namespace App\Dao\Base;

use Hyperf\Context\Context;
use Hyperf\DbConnection\Db;

abstract class BaseDao
{
    /**
     * 表名
     */
    protected string $table;
    
    /**
     * 是否启用租户过滤
     */
    protected bool $enableTenantFilter = true;
    
    /**
     * 获取当前租户ID
     */
    protected function getTenantId(): ?int
    {
        return Context::get('tenant_id');
    }
    
    /**
     * 获取查询构造器（自动添加租户过滤）
     */
    protected function query()
    {
        $query = Db::table($this->table);
        
        // 自动添加租户过滤
        if ($this->enableTenantFilter) {
            $tenantId = $this->getTenantId();
            if ($tenantId) {
                $query->where('tenant_id', $tenantId);
            }
        }
        
        return $query;
    }
    
    /**
     * 查询单条数据
     */
    public function findById(int $id): ?array
    {
        $result = $this->query()
            ->where('id', $id)
            ->first();
        
        return $result ? (array) $result : null;
    }
    
    /**
     * 批量查询
     */
    public function findByIds(array $ids): array
    {
        if (empty($ids)) {
            return [];
        }
        
        $result = $this->query()
            ->whereIn('id', $ids)
            ->get();
        
        return $result->toArray();
    }
    
    /**
     * 分页查询
     */
    public function paginate(array $where = [], int $page = 1, int $pageSize = 20): array
    {
        $query = $this->buildWhere($this->query(), $where);
        
        // 总数
        $total = $query->count();
        
        // 数据
        $list = $query->offset(($page - 1) * $pageSize)
            ->limit($pageSize)
            ->get()
            ->toArray();
        
        return [
            'list' => $list,
            'total' => $total,
            'page' => $page,
            'page_size' => $pageSize,
            'page_total' => ceil($total / $pageSize),
        ];
    }
    
    /**
     * 插入数据（自动添加 tenant_id）
     */
    public function insert(array $data): int
    {
        // 自动添加租户ID
        if ($this->enableTenantFilter) {
            $data['tenant_id'] = $this->getTenantId();
        }
        
        // 添加创建时间
        if (!isset($data['created_at'])) {
            $data['created_at'] = date('Y-m-d H:i:s');
        }
        
        return Db::table($this->table)->insertGetId($data);
    }
    
    /**
     * 批量插入
     */
    public function batchInsert(array $dataList): bool
    {
        if (empty($dataList)) {
            return true;
        }
        
        // 自动添加租户ID
        if ($this->enableTenantFilter) {
            $tenantId = $this->getTenantId();
            foreach ($dataList as &$data) {
                $data['tenant_id'] = $tenantId;
                if (!isset($data['created_at'])) {
                    $data['created_at'] = date('Y-m-d H:i:s');
                }
            }
        }
        
        return Db::table($this->table)->insert($dataList);
    }
    
    /**
     * 更新数据
     */
    public function update(int $id, array $data): int
    {
        // 添加更新时间
        if (!isset($data['updated_at'])) {
            $data['updated_at'] = date('Y-m-d H:i:s');
        }
        
        return $this->query()
            ->where('id', $id)
            ->update($data);
    }
    
    /**
     * 删除数据（软删除）
     */
    public function delete(int $id): int
    {
        return $this->update($id, ['status' => 3]);
    }
    
    /**
     * 构建查询条件
     */
    protected function buildWhere($query, array $where)
    {
        foreach ($where as $key => $value) {
            if (is_array($value)) {
                // 支持 IN 查询
                $query->whereIn($key, $value);
            } else {
                $query->where($key, $value);
            }
        }
        
        return $query;
    }
}
```

### 5.3 租户模型（全局作用域）

```php
<?php
namespace App\Model\Base;

use Hyperf\Context\Context;
use Hyperf\DbConnection\Model\Model;

abstract class TenantModel extends Model
{
    /**
     * 模型启动
     */
    protected static function boot()
    {
        parent::boot();
        
        // 添加全局作用域：自动过滤租户
        static::addGlobalScope('tenant', function ($query) {
            $tenantId = Context::get('tenant_id');
            if ($tenantId) {
                $query->where('tenant_id', $tenantId);
            }
        });
        
        // 模型创建事件：自动设置租户ID
        static::creating(function ($model) {
            if (!$model->tenant_id) {
                $model->tenant_id = Context::get('tenant_id');
            }
        });
    }
}
```

### 5.4 租户服务层

```php
<?php
namespace App\Service\Tenant;

use Hyperf\Di\Annotation\Inject;
use Hyperf\DbConnection\Db;
use App\Dao\Tenant\TenantDao;
use App\Dao\Tenant\TenantConfigDao;
use App\Constants\TenantStatus;
use App\Constants\BillingPlan;
use App\Exception\TenantException;

class TenantService
{
    #[Inject]
    protected TenantDao $tenantDao;
    
    #[Inject]
    protected TenantConfigDao $tenantConfigDao;
    
    /**
     * 创建租户
     */
    public function createTenant(array $data): array
    {
        // 参数验证
        $this->validateTenantData($data);
        
        // 检查租户标识是否已存在
        if ($this->tenantDao->existsBySlug($data['slug'])) {
            throw new TenantException('Tenant slug already exists');
        }
        
        // 事务处理
        Db::beginTransaction();
        try {
            // 1. 创建租户
            $tenantData = [
                'name' => $data['name'],
                'slug' => $data['slug'],
                'domain' => $data['domain'] ?? null,
                'plan' => $data['plan'] ?? BillingPlan::BASIC,
                'status' => TenantStatus::ACTIVE,
                'max_users' => $this->getMaxUsersByPlan($data['plan'] ?? BillingPlan::BASIC),
                'max_storage' => $this->getMaxStorageByPlan($data['plan'] ?? BillingPlan::BASIC),
                'contact_name' => $data['contact_name'] ?? null,
                'contact_email' => $data['contact_email'] ?? null,
                'contact_phone' => $data['contact_phone'] ?? null,
                'expired_at' => date('Y-m-d H:i:s', strtotime('+1 year')),
            ];
            
            $tenantId = $this->tenantDao->insert($tenantData);
            
            // 2. 初始化租户配置
            $this->initTenantConfig($tenantId);
            
            // 3. 创建默认管理员账户
            $this->createDefaultAdmin($tenantId, $data);
            
            // 4. 初始化租户数据（角色、权限等）
            $this->initTenantData($tenantId);
            
            Db::commit();
            
            // 5. 触发租户创建事件（异步任务）
            // Event::dispatch(new TenantCreated($tenantId));
            
            return $this->tenantDao->findById($tenantId);
            
        } catch (\Exception $e) {
            Db::rollBack();
            throw new TenantException('Failed to create tenant: ' . $e->getMessage());
        }
    }
    
    /**
     * 根据标识获取租户
     */
    public function getTenantBySlug(string $slug): ?array
    {
        return $this->tenantDao->findBySlug($slug);
    }
    
    /**
     * 根据域名获取租户
     */
    public function getTenantByDomain(string $domain): ?array
    {
        return $this->tenantDao->findByDomain($domain);
    }
    
    /**
     * 更新租户信息
     */
    public function updateTenant(int $tenantId, array $data): bool
    {
        // 验证租户是否存在
        $tenant = $this->tenantDao->findById($tenantId);
        if (!$tenant) {
            throw new TenantException('Tenant not found');
        }
        
        // 更新租户信息
        $updateData = array_filter([
            'name' => $data['name'] ?? null,
            'domain' => $data['domain'] ?? null,
            'contact_name' => $data['contact_name'] ?? null,
            'contact_email' => $data['contact_email'] ?? null,
            'contact_phone' => $data['contact_phone'] ?? null,
        ]);
        
        return $this->tenantDao->update($tenantId, $updateData) > 0;
    }
    
    /**
     * 禁用租户
     */
    public function disableTenant(int $tenantId): bool
    {
        return $this->tenantDao->update($tenantId, [
            'status' => TenantStatus::DISABLED
        ]) > 0;
    }
    
    /**
     * 启用租户
     */
    public function enableTenant(int $tenantId): bool
    {
        return $this->tenantDao->update($tenantId, [
            'status' => TenantStatus::ACTIVE
        ]) > 0;
    }
    
    /**
     * 升级租户套餐
     */
    public function upgradePlan(int $tenantId, string $newPlan): bool
    {
        Db::beginTransaction();
        try {
            // 更新租户套餐
            $this->tenantDao->update($tenantId, [
                'plan' => $newPlan,
                'max_users' => $this->getMaxUsersByPlan($newPlan),
                'max_storage' => $this->getMaxStorageByPlan($newPlan),
            ]);
            
            // 创建账单记录
            // $this->billingService->createUpgradeRecord($tenantId, $newPlan);
            
            Db::commit();
            return true;
        } catch (\Exception $e) {
            Db::rollBack();
            throw new TenantException('Failed to upgrade plan: ' . $e->getMessage());
        }
    }
    
    /**
     * 获取租户配置
     */
    public function getTenantConfig(int $tenantId, string $key, $default = null)
    {
        $config = $this->tenantConfigDao->getConfig($tenantId, $key);
        return $config ? $config['config_value'] : $default;
    }
    
    /**
     * 设置租户配置
     */
    public function setTenantConfig(int $tenantId, string $key, $value): bool
    {
        return $this->tenantConfigDao->setConfig($tenantId, $key, $value);
    }
    
    /**
     * 初始化租户配置
     */
    private function initTenantConfig(int $tenantId): void
    {
        $defaultConfigs = [
            'theme' => 'default',
            'timezone' => 'Asia/Shanghai',
            'language' => 'zh_CN',
            'date_format' => 'Y-m-d',
            'time_format' => 'H:i:s',
            'currency' => 'CNY',
        ];
        
        foreach ($defaultConfigs as $key => $value) {
            $this->tenantConfigDao->insert([
                'tenant_id' => $tenantId,
                'config_key' => $key,
                'config_value' => $value,
                'config_type' => 'string',
            ]);
        }
    }
    
    /**
     * 创建默认管理员
     */
    private function createDefaultAdmin(int $tenantId, array $data): void
    {
        // TODO: 实现创建管理员账户逻辑
        // $this->userService->createUser($tenantId, [
        //     'username' => $data['admin_username'],
        //     'email' => $data['admin_email'],
        //     'password' => $data['admin_password'],
        //     'is_admin' => 1,
        // ]);
    }
    
    /**
     * 初始化租户数据
     */
    private function initTenantData(int $tenantId): void
    {
        // TODO: 初始化默认角色、权限等
    }
    
    /**
     * 根据套餐获取最大用户数
     */
    private function getMaxUsersByPlan(string $plan): int
    {
        $limits = [
            BillingPlan::BASIC => 10,
            BillingPlan::PROFESSIONAL => 50,
            BillingPlan::ENTERPRISE => 999999,
        ];
        
        return $limits[$plan] ?? 10;
    }
    
    /**
     * 根据套餐获取最大存储空间
     */
    private function getMaxStorageByPlan(string $plan): int
    {
        $limits = [
            BillingPlan::BASIC => 1 * 1024 * 1024 * 1024, // 1GB
            BillingPlan::PROFESSIONAL => 10 * 1024 * 1024 * 1024, // 10GB
            BillingPlan::ENTERPRISE => 100 * 1024 * 1024 * 1024, // 100GB
        ];
        
        return $limits[$plan] ?? 1 * 1024 * 1024 * 1024;
    }
    
    /**
     * 验证租户数据
     */
    private function validateTenantData(array $data): void
    {
        if (empty($data['name'])) {
            throw new TenantException('Tenant name is required');
        }
        
        if (empty($data['slug'])) {
            throw new TenantException('Tenant slug is required');
        }
        
        // 验证 slug 格式
        if (!preg_match('/^[a-z0-9-]+$/', $data['slug'])) {
            throw new TenantException('Invalid tenant slug format');
        }
    }
}
```

### 5.5 租户控制器

```php
<?php
namespace App\Controller\Admin;

use Hyperf\Di\Annotation\Inject;
use Hyperf\HttpServer\Annotation\Controller;
use Hyperf\HttpServer\Annotation\GetMapping;
use Hyperf\HttpServer\Annotation\PostMapping;
use Hyperf\HttpServer\Annotation\PutMapping;
use Hyperf\HttpServer\Annotation\DeleteMapping;
use Hyperf\HttpServer\Contract\RequestInterface;
use App\Service\Tenant\TenantService;
use App\Request\Tenant\CreateTenantRequest;
use App\Request\Tenant\UpdateTenantRequest;

#[Controller(prefix: '/api/admin/tenants')]
class TenantController extends AbstractController
{
    #[Inject]
    protected TenantService $tenantService;
    
    /**
     * 租户列表
     */
    #[GetMapping('')]
    public function index(RequestInterface $request)
    {
        $page = (int) $request->input('page', 1);
        $pageSize = (int) $request->input('page_size', 20);
        $where = [];
        
        // 搜索条件
        if ($name = $request->input('name')) {
            $where['name'] = $name;
        }
        if ($status = $request->input('status')) {
            $where['status'] = $status;
        }
        
        $result = $this->tenantService->getTenantList($where, $page, $pageSize);
        
        return $this->success($result);
    }
    
    /**
     * 创建租户
     */
    #[PostMapping('')]
    public function create(CreateTenantRequest $request)
    {
        $data = $request->validated();
        $tenant = $this->tenantService->createTenant($data);
        
        return $this->success($tenant, 'Tenant created successfully');
    }
    
    /**
     * 租户详情
     */
    #[GetMapping('/{id:\d+}')]
    public function show(int $id)
    {
        $tenant = $this->tenantService->getTenantById($id);
        
        if (!$tenant) {
            return $this->error('Tenant not found', 404);
        }
        
        return $this->success($tenant);
    }
    
    /**
     * 更新租户
     */
    #[PutMapping('/{id:\d+}')]
    public function update(int $id, UpdateTenantRequest $request)
    {
        $data = $request->validated();
        $result = $this->tenantService->updateTenant($id, $data);
        
        return $this->success([], 'Tenant updated successfully');
    }
    
    /**
     * 禁用租户
     */
    #[PostMapping('/{id:\d+}/disable')]
    public function disable(int $id)
    {
        $this->tenantService->disableTenant($id);
        
        return $this->success([], 'Tenant disabled successfully');
    }
    
    /**
     * 启用租户
     */
    #[PostMapping('/{id:\d+}/enable')]
    public function enable(int $id)
    {
        $this->tenantService->enableTenant($id);
        
        return $this->success([], 'Tenant enabled successfully');
    }
    
    /**
     * 删除租户
     */
    #[DeleteMapping('/{id:\d+}')]
    public function delete(int $id)
    {
        $this->tenantService->deleteTenant($id);
        
        return $this->success([], 'Tenant deleted successfully');
    }
}
```

---

## 六、代码示例

### 6.1 完整的用户管理示例

#### UserDao.php
```php
<?php
namespace App\Dao\User;

use App\Dao\Base\BaseDao;

class UserDao extends BaseDao
{
    protected string $table = 'users';
    
    /**
     * 根据用户名查找用户
     */
    public function findByUsername(string $username): ?array
    {
        $result = $this->query()
            ->where('username', $username)
            ->first();
        
        return $result ? (array) $result : null;
    }
    
    /**
     * 根据邮箱查找用户
     */
    public function findByEmail(string $email): ?array
    {
        $result = $this->query()
            ->where('email', $email)
            ->first();
        
        return $result ? (array) $result : null;
    }
    
    /**
     * 用户名是否存在
     */
    public function existsByUsername(string $username): bool
    {
        return $this->query()
            ->where('username', $username)
            ->exists();
    }
    
    /**
     * 更新最后登录信息
     */
    public function updateLastLogin(int $userId, string $ip): int
    {
        return $this->update($userId, [
            'last_login_at' => date('Y-m-d H:i:s'),
            'last_login_ip' => $ip,
        ]);
    }
}
```

#### UserService.php
```php
<?php
namespace App\Service\User;

use Hyperf\Di\Annotation\Inject;
use Hyperf\Context\Context;
use App\Dao\User\UserDao;
use App\Exception\BusinessException;

class UserService
{
    #[Inject]
    protected UserDao $userDao;
    
    /**
     * 创建用户
     */
    public function createUser(array $data): array
    {
        $tenantId = Context::get('tenant_id');
        
        // 检查用户名是否已存在
        if ($this->userDao->existsByUsername($data['username'])) {
            throw new BusinessException('Username already exists');
        }
        
        // 准备用户数据
        $userData = [
            'username' => $data['username'],
            'email' => $data['email'],
            'mobile' => $data['mobile'] ?? null,
            'password' => password_hash($data['password'], PASSWORD_DEFAULT),
            'real_name' => $data['real_name'] ?? null,
            'status' => 1,
            'is_admin' => $data['is_admin'] ?? 0,
        ];
        
        // 插入用户
        $userId = $this->userDao->insert($userData);
        
        // 返回用户信息
        return $this->userDao->findById($userId);
    }
    
    /**
     * 获取用户列表
     */
    public function getUserList(array $where = [], int $page = 1, int $pageSize = 20): array
    {
        return $this->userDao->paginate($where, $page, $pageSize);
    }
    
    /**
     * 用户登录
     */
    public function login(string $username, string $password, string $ip): array
    {
        // 查找用户
        $user = $this->userDao->findByUsername($username);
        
        if (!$user) {
            throw new BusinessException('Invalid username or password');
        }
        
        // 验证密码
        if (!password_verify($password, $user['password'])) {
            throw new BusinessException('Invalid username or password');
        }
        
        // 检查用户状态
        if ($user['status'] != 1) {
            throw new BusinessException('User is disabled');
        }
        
        // 更新最后登录信息
        $this->userDao->updateLastLogin($user['id'], $ip);
        
        // 生成 Token
        // $token = $this->jwtService->generateToken($user);
        
        return [
            'user' => $user,
            // 'token' => $token,
        ];
    }
}
```

#### UserController.php
```php
<?php
namespace App\Controller\Api;

use Hyperf\Di\Annotation\Inject;
use Hyperf\HttpServer\Annotation\Controller;
use Hyperf\HttpServer\Annotation\GetMapping;
use Hyperf\HttpServer\Annotation\PostMapping;
use Hyperf\HttpServer\Contract\RequestInterface;
use App\Service\User\UserService;

#[Controller(prefix: '/api/users')]
class UserController extends AbstractController
{
    #[Inject]
    protected UserService $userService;
    
    /**
     * 用户列表
     */
    #[GetMapping('')]
    public function index(RequestInterface $request)
    {
        $page = (int) $request->input('page', 1);
        $pageSize = (int) $request->input('page_size', 20);
        $where = [];
        
        if ($status = $request->input('status')) {
            $where['status'] = $status;
        }
        
        $result = $this->userService->getUserList($where, $page, $pageSize);
        
        return $this->success($result);
    }
    
    /**
     * 创建用户
     */
    #[PostMapping('')]
    public function create(RequestInterface $request)
    {
        $data = [
            'username' => $request->input('username'),
            'email' => $request->input('email'),
            'password' => $request->input('password'),
            'real_name' => $request->input('real_name'),
        ];
        
        $user = $this->userService->createUser($data);
        
        return $this->success($user, 'User created successfully');
    }
}
```

### 6.2 配置文件示例

#### config/autoload/tenant.php
```php
<?php
return [
    // 租户识别方式：domain, header, path
    'resolution_method' => 'domain',
    
    // 域名配置
    'domain' => [
        'pattern' => '/^([a-z0-9-]+)\.app\.com$/',
        'main_domain' => 'app.com',
    ],
    
    // 请求头配置
    'header' => [
        'key' => 'X-Tenant-Id',
    ],
    
    // 路径配置
    'path' => [
        'prefix' => '/tenant/',
    ],
    
    // 默认套餐配置
    'default_plan' => 'basic',
    
    // 套餐限制
    'plans' => [
        'basic' => [
            'name' => '基础版',
            'max_users' => 10,
            'max_storage' => 1073741824, // 1GB
            'features' => ['basic_feature'],
        ],
        'professional' => [
            'name' => '专业版',
            'max_users' => 50,
            'max_storage' => 10737418240, // 10GB
            'features' => ['basic_feature', 'pro_feature'],
        ],
        'enterprise' => [
            'name' => '企业版',
            'max_users' => 999999,
            'max_storage' => 107374182400, // 100GB
            'features' => ['basic_feature', 'pro_feature', 'enterprise_feature'],
        ],
    ],
];
```

---

## 七、部署方案

### 7.1 Docker 部署

#### docker-compose.yml
```yaml
version: '3.8'

services:
  # Hyperf 应用
  hyperf:
    image: hyperf/hyperf:8.1-alpine-v3.16-swoole
    container_name: hyperf-saas
    volumes:
      - ./:/opt/www
    working_dir: /opt/www
    command: php bin/hyperf.php start
    ports:
      - "9501:9501"
    environment:
      - APP_ENV=production
      - DB_HOST=mysql
      - REDIS_HOST=redis
    depends_on:
      - mysql
      - redis
    networks:
      - saas-network

  # MySQL 数据库
  mysql:
    image: mysql:8.0
    container_name: hyperf-saas-mysql
    environment:
      - MYSQL_ROOT_PASSWORD=root123
      - MYSQL_DATABASE=saas_db
    volumes:
      - ./storage/mysql:/var/lib/mysql
    ports:
      - "3306:3306"
    networks:
      - saas-network

  # Redis 缓存
  redis:
    image: redis:7-alpine
    container_name: hyperf-saas-redis
    volumes:
      - ./storage/redis:/data
    ports:
      - "6379:6379"
    networks:
      - saas-network

  # Nginx 反向代理
  nginx:
    image: nginx:alpine
    container_name: hyperf-saas-nginx
    volumes:
      - ./docker/nginx/nginx.conf:/etc/nginx/nginx.conf
      - ./docker/nginx/conf.d:/etc/nginx/conf.d
    ports:
      - "80:80"
      - "443:443"
    depends_on:
      - hyperf
    networks:
      - saas-network

networks:
  saas-network:
    driver: bridge
```

### 7.2 Nginx 配置

#### docker/nginx/conf.d/default.conf
```nginx
# 管理后台
server {
    listen 80;
    server_name admin.app.com;
    
    location / {
        proxy_pass http://hyperf:9501;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

# 租户通配符域名
server {
    listen 80;
    server_name ~^(?<tenant>[a-z0-9-]+)\.app\.com$;
    
    location / {
        proxy_pass http://hyperf:9501;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Tenant-Slug $tenant;
    }
}
```

### 7.3 生产环境优化

#### 1. 数据库优化
```sql
-- 开启慢查询日志
SET GLOBAL slow_query_log = 'ON';
SET GLOBAL long_query_time = 1;

-- 优化表结构
ALTER TABLE users ADD INDEX idx_tenant_status (tenant_id, status);
ALTER TABLE orders ADD INDEX idx_tenant_created (tenant_id, created_at);

-- 分区表（按租户ID）
ALTER TABLE orders PARTITION BY HASH(tenant_id) PARTITIONS 100;
```

#### 2. Redis 缓存策略
```php
// 租户配置缓存 - 1小时
$cacheKey = "tenant:{$tenantId}:config";
$ttl = 3600;

// 用户权限缓存 - 30分钟
$cacheKey = "tenant:{$tenantId}:user:{$userId}:permissions";
$ttl = 1800;

// 热点数据缓存 - 5分钟
$cacheKey = "tenant:{$tenantId}:hot:data";
$ttl = 300;
```

#### 3. 协程并发优化
```php
use Hyperf\Coroutine\Parallel;

// 并发查询多个租户数据
$parallel = new Parallel(10);

foreach ($tenantIds as $tenantId) {
    $parallel->add(function () use ($tenantId) {
        return $this->tenantService->getTenantData($tenantId);
    });
}

$results = $parallel->wait();
```

### 7.4 监控与日志

#### 1. 应用监控
- **Prometheus + Grafana**：监控 QPS、响应时间、错误率
- **Sentry**：异常监控和追踪
- **ELK Stack**：日志收集和分析

#### 2. 租户级别监控
```php
// 记录租户操作日志
$this->logger->info('Tenant operation', [
    'tenant_id' => $tenantId,
    'operation' => 'create_user',
    'user_id' => $userId,
    'timestamp' => time(),
]);

// 统计租户API调用量
$redis->incr("tenant:{$tenantId}:api:calls:" . date('Ymd'));
```

---

## 八、总结

### 8.1 SaaS 系统设计核心要点

1. **多租户隔离**：通过 `tenant_id` 实现数据隔离，确保租户数据安全
2. **租户识别**：使用域名识别机制，提供独立子域名访问
3. **自动过滤**：在 Dao 和 Model 层自动添加租户过滤，避免数据泄露
4. **配置隔离**：每个租户独立配置，支持个性化定制
5. **权限隔离**：基于 RBAC 的多租户权限管理
6. **计费管理**：支持多种套餐，灵活计费
7. **性能优化**：使用 Hyperf 协程特性，提升并发性能
8. **可扩展性**：支持水平扩展，满足大规模租户需求

### 8.2 技术优势

- **Hyperf 协程**：高并发、低延迟
- **共享 Schema**：成本低、维护简单
- **自动隔离**：应用层实现，灵活可控
- **Docker 部署**：快速部署、易于扩展

### 8.3 适用场景

- ✅ B2B SaaS 应用（企业管理软件、CRM、ERP等）
- ✅ 多商户电商平台
- ✅ 在线教育平台
- ✅ 项目管理工具
- ✅ 客服系统

---

## 附录

### A. 常用命令

```bash
# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f hyperf

# 停止服务
docker-compose down

# 数据库迁移
php bin/hyperf.php migrate

# 清除缓存
php bin/hyperf.php cache:clear
```

### B. 参考资料

- [Hyperf 官方文档](https://hyperf.wiki/)
- [多租户架构设计模式](https://docs.microsoft.com/zh-cn/azure/architecture/guide/multitenant/)
- [SaaS 架构最佳实践](https://aws.amazon.com/cn/saas/)

---

**文档版本**：v1.0  
**更新时间**：2024-01-15  
**作者**：AI Assistant

