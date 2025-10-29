# go-zero 微服务框架详解

> go-zero 是一个集成了各种工程实践的 Web 和 RPC 框架，专注于微服务开发。

## 1. go-zero 简介

### 1.1 特点
- **代码自动生成**：通过 goctl 工具生成代码
- **API 定义**：使用 .api 文件定义接口
- **服务治理**：内置熔断、限流、降级、负载均衡
- **RPC 支持**：基于 gRPC 的高性能 RPC
- **链路追踪**：集成 OpenTelemetry
- **服务监控**：Prometheus 指标
- **缓存机制**：自动缓存管理

### 1.2 核心组件
- **goctl**：代码生成工具
- **api**：HTTP 服务
- **rpc**：RPC 服务
- **zrpc**：RPC 客户端
- **redis**：Redis 客户端
- **sqlx**：数据库操作
- **breaker**：熔断器
- **limit**：限流器

### 1.3 安装
```bash
# 安装 goctl
go install github.com/zeromicro/go-zero/tools/goctl@latest

# 验证安装
goctl --version
```

## 2. API 服务

### 2.1 创建 API 服务
```bash
# 创建项目
goctl api new demo

# 目录结构
demo/
├── demo.api          # API 定义文件
├── demo.go           # 主入口
├── etc/
│   └── demo-api.yaml # 配置文件
└── internal/
    ├── config/
    │   └── config.go
    ├── handler/
    │   └── routes.go
    ├── logic/
    │   └── demologic.go
    ├── svc/
    │   └── servicecontext.go
    └── types/
        └── types.go
```

### 2.2 API 定义
```api
// demo.api
syntax = "v1"

info(
    title: "demo api"
    desc: "demo api description"
    author: "your name"
    email: "your@email.com"
    version: "v1"
)

type (
    // 请求
    LoginReq {
        Username string `json:"username"`
        Password string `json:"password"`
    }
    
    // 响应
    LoginResp {
        Code    int    `json:"code"`
        Message string `json:"message"`
        Token   string `json:"token"`
    }
    
    UserInfoResp {
        ID    int64  `json:"id"`
        Name  string `json:"name"`
        Email string `json:"email"`
    }
)

// 不需要认证的接口
@server(
    group: auth
)
service demo {
    @doc "用户登录"
    @handler login
    post /api/login (LoginReq) returns (LoginResp)
}

// 需要认证的接口
@server(
    jwt: Auth          // 启用 JWT 认证
    group: user
    prefix: /api/v1    // 路由前缀
)
service demo {
    @doc "获取用户信息"
    @handler userInfo
    get /user/info returns (UserInfoResp)
    
    @doc "更新用户信息"
    @handler updateUser
    put /user/:id (UserInfoResp) returns (UserInfoResp)
}
```

### 2.3 生成代码
```bash
# 生成 API 代码
goctl api go -api demo.api -dir .

# 生成后的目录结构
internal/
├── handler/
│   ├── auth/
│   │   └── loginhandler.go
│   └── user/
│       ├── userinfohandler.go
│       └── updateuserhandler.go
├── logic/
│   ├── auth/
│   │   └── loginlogic.go
│   └── user/
│       ├── userinfologic.go
│       └── updateuserlogic.go
└── types/
    └── types.go
```

### 2.4 业务逻辑实现
```go
// internal/logic/auth/loginlogic.go
package auth

import (
    "context"
    "demo/internal/svc"
    "demo/internal/types"
    "github.com/zeromicro/go-zero/core/logx"
)

type LoginLogic struct {
    logx.Logger
    ctx    context.Context
    svcCtx *svc.ServiceContext
}

func NewLoginLogic(ctx context.Context, svcCtx *svc.ServiceContext) *LoginLogic {
    return &LoginLogic{
        Logger: logx.WithContext(ctx),
        ctx:    ctx,
        svcCtx: svcCtx,
    }
}

func (l *LoginLogic) Login(req *types.LoginReq) (resp *types.LoginResp, err error) {
    // 验证用户名密码
    if req.Username != "admin" || req.Password != "123456" {
        return &types.LoginResp{
            Code:    401,
            Message: "Invalid username or password",
        }, nil
    }
    
    // 生成 JWT Token
    token, err := l.svcCtx.JwtAuth.GetToken(1, time.Now().Unix())
    if err != nil {
        return nil, err
    }
    
    return &types.LoginResp{
        Code:    200,
        Message: "Login successful",
        Token:   token,
    }, nil
}
```

### 2.5 配置文件
```yaml
# etc/demo-api.yaml
Name: demo-api
Host: 0.0.0.0
Port: 8888

# JWT 配置
Auth:
  AccessSecret: your-access-secret
  AccessExpire: 86400  # 24 小时

# 数据库配置
Mysql:
  DataSource: user:password@tcp(localhost:3306)/dbname?charset=utf8mb4&parseTime=true

# Redis 配置
Redis:
  Host: localhost:6379
  Type: node
  Pass: ""

# 日志配置
Log:
  ServiceName: demo-api
  Mode: file
  Path: logs
  Level: info
```

## 3. RPC 服务

### 3.1 创建 RPC 服务
```bash
# 创建 RPC 服务
goctl rpc new demo

# 或从 proto 文件生成
goctl rpc protoc demo.proto --go_out=. --go-grpc_out=. --zrpc_out=.
```

### 3.2 Proto 定义
```protobuf
// demo.proto
syntax = "proto3";

package demo;

option go_package = "./demo";

message PingReq {
  string ping = 1;
}

message PingResp {
  string pong = 1;
}

message UserInfoReq {
  int64 id = 1;
}

message UserInfoResp {
  int64 id = 1;
  string name = 2;
  string email = 3;
}

service Demo {
  rpc Ping(PingReq) returns(PingResp);
  rpc GetUserInfo(UserInfoReq) returns(UserInfoResp);
}
```

### 3.3 生成 RPC 代码
```bash
# 生成代码
goctl rpc protoc demo.proto --go_out=. --go-grpc_out=. --zrpc_out=.

# 目录结构
demo/
├── demo.go
├── demo.proto
├── democlient/
│   └── demo.go       # RPC 客户端
├── etc/
│   └── demo.yaml     # 配置文件
├── internal/
│   ├── config/
│   ├── logic/
│   │   ├── pinglogic.go
│   │   └── getuserinfologic.go
│   ├── server/
│   │   └── demoserver.go
│   └── svc/
│       └── servicecontext.go
└── pb/
    └── demo.pb.go    # proto 生成的 Go 代码
```

### 3.4 实现 RPC 逻辑
```go
// internal/logic/getuserinfologic.go
package logic

import (
    "context"
    "demo/internal/svc"
    "demo/pb"
    "github.com/zeromicro/go-zero/core/logx"
)

type GetUserInfoLogic struct {
    ctx    context.Context
    svcCtx *svc.ServiceContext
    logx.Logger
}

func NewGetUserInfoLogic(ctx context.Context, svcCtx *svc.ServiceContext) *GetUserInfoLogic {
    return &GetUserInfoLogic{
        ctx:    ctx,
        svcCtx: svcCtx,
        Logger: logx.WithContext(ctx),
    }
}

func (l *GetUserInfoLogic) GetUserInfo(in *pb.UserInfoReq) (*pb.UserInfoResp, error) {
    // 从数据库查询用户信息
    // ...
    
    return &pb.UserInfoResp{
        Id:    in.Id,
        Name:  "Alice",
        Email: "alice@example.com",
    }, nil
}
```

### 3.5 RPC 客户端调用
```go
// 在 API 服务中调用 RPC 服务
package logic

import (
    "context"
    "demo/democlient"
    "demo/pb"
)

type UserInfoLogic struct {
    // ...
    demoRpc democlient.Demo
}

func (l *UserInfoLogic) UserInfo() (*types.UserInfoResp, error) {
    // 调用 RPC 服务
    resp, err := l.demoRpc.GetUserInfo(l.ctx, &pb.UserInfoReq{
        Id: 123,
    })
    if err != nil {
        return nil, err
    }
    
    return &types.UserInfoResp{
        ID:    resp.Id,
        Name:  resp.Name,
        Email: resp.Email,
    }, nil
}
```

## 4. 服务治理

### 4.1 熔断器
```go
import "github.com/zeromicro/go-zero/core/breaker"

// 配置熔断器
breakerConf := breaker.BreakerConf{
    Acceptable: 100,  // 可接受的错误率 (%)
}

// 使用熔断器
err := breaker.DoWithAcceptable(func() error {
    // 调用外部服务
    return callExternalService()
}, breakerConf.Acceptable)

if err == breaker.ErrServiceUnavailable {
    // 服务熔断
    return errors.New("service unavailable")
}
```

### 4.2 限流
```go
import "github.com/zeromicro/go-zero/core/limit"

// 创建限流器（每秒 100 个请求）
limiter := limit.NewPeriodLimit(1, 100, redis, "user-service")

// 使用限流器
code, err := limiter.Take("user:123")
if err != nil {
    return err
}

switch code {
case limit.OverQuota:
    return errors.New("rate limit exceeded")
case limit.Allowed:
    // 处理请求
case limit.HitQuota:
    // 接近限制
}
```

### 4.3 负载均衡
```yaml
# RPC 客户端配置
RpcConf:
  Endpoints:
    - 127.0.0.1:8080
    - 127.0.0.1:8081
    - 127.0.0.1:8082
  
  # 负载均衡策略
  # p2c (默认): Power of Two Choices
  # round_robin: 轮询
  # random: 随机
  # consistent_hash: 一致性哈希
```

### 4.4 服务注册与发现
```yaml
# 使用 etcd
RpcConf:
  Etcd:
    Hosts:
      - 127.0.0.1:2379
    Key: demo.rpc
```

```go
// RPC 服务端注册
import "github.com/zeromicro/go-zero/zrpc"

s := zrpc.MustNewServer(c.RpcServerConf, func(grpcServer *grpc.Server) {
    pb.RegisterDemoServer(grpcServer, server.NewDemoServer(ctx))
})

// RPC 客户端发现
client := zrpc.MustNewClient(c.RpcClientConf)
conn := client.Conn()
```

## 5. 数据库操作

### 5.1 MySQL
```go
// 配置
type Config struct {
    Mysql struct {
        DataSource string
    }
}

// 初始化
import "github.com/zeromicro/go-zero/core/stores/sqlx"

conn := sqlx.NewMysql(c.Mysql.DataSource)

// 查询
type User struct {
    ID    int64  `db:"id"`
    Name  string `db:"name"`
    Email string `db:"email"`
}

var user User
err := conn.QueryRow(&user, "SELECT id, name, email FROM users WHERE id = ?", 1)

// 插入
result, err := conn.Exec("INSERT INTO users (name, email) VALUES (?, ?)", "Alice", "alice@example.com")

// 更新
_, err := conn.Exec("UPDATE users SET name = ? WHERE id = ?", "Bob", 1)

// 删除
_, err := conn.Exec("DELETE FROM users WHERE id = ?", 1)
```

### 5.2 Redis
```go
// 配置
type Config struct {
    Redis redis.RedisConf
}

// 初始化
import "github.com/zeromicro/go-zero/core/stores/redis"

rds := redis.MustNewRedis(c.Redis)

// 设置值
err := rds.Set("key", "value")

// 获取值
val, err := rds.Get("key")

// 设置过期时间
err := rds.Setex("key", "value", 60)

// 删除
_, err := rds.Del("key")

// 哈希操作
err := rds.Hset("user:1", "name", "Alice")
val, err := rds.Hget("user:1", "name")
```

### 5.3 缓存
```go
import "github.com/zeromicro/go-zero/core/stores/cache"

// 创建缓存
c := cache.New(c.CacheRedis, cache.WithExpiry(time.Hour))

// 获取或设置
var user User
err := c.Take(&user, "user:1", func(v interface{}) error {
    // 缓存未命中，从数据库加载
    return conn.QueryRow(v, "SELECT * FROM users WHERE id = ?", 1)
})

// 删除缓存
c.Del("user:1")
```

## 6. 中间件

### 6.1 全局中间件
```go
// demo.go
func main() {
    var c config.Config
    conf.MustLoad(*configFile, &c)
    
    server := rest.MustNewServer(c.RestConf)
    defer server.Stop()
    
    // 添加全局中间件
    server.Use(middleware.LogMiddleware)
    
    handler.RegisterHandlers(server, ctx)
    server.Start()
}
```

### 6.2 自定义中间件
```go
// internal/middleware/log.go
package middleware

import (
    "net/http"
    "github.com/zeromicro/go-zero/core/logx"
)

func LogMiddleware(next http.HandlerFunc) http.HandlerFunc {
    return func(w http.ResponseWriter, r *http.Request) {
        logx.Infof("Request: %s %s", r.Method, r.URL.Path)
        next(w, r)
    }
}
```

### 6.3 在 API 中使用中间件
```api
// 指定中间件
@server(
    middleware: Auth  // 使用 Auth 中间件
    group: user
)
service demo {
    @handler userInfo
    get /user/info returns (UserInfoResp)
}
```

```go
// internal/middleware/authmiddleware.go
package middleware

import "net/http"

type AuthMiddleware struct {
}

func NewAuthMiddleware() *AuthMiddleware {
    return &AuthMiddleware{}
}

func (m *AuthMiddleware) Handle(next http.HandlerFunc) http.HandlerFunc {
    return func(w http.ResponseWriter, r *http.Request) {
        // 认证逻辑
        token := r.Header.Get("Authorization")
        if token == "" {
            http.Error(w, "Unauthorized", http.StatusUnauthorized)
            return
        }
        
        next(w, r)
    }
}
```

## 7. 链路追踪

### 7.1 配置
```yaml
# etc/demo-api.yaml
Telemetry:
  Name: demo-api
  Endpoint: http://localhost:14268/api/traces
  Sampler: 1.0
  Batcher: jaeger
```

### 7.2 使用
```go
import (
    "go.opentelemetry.io/otel"
    "go.opentelemetry.io/otel/attribute"
    "go.opentelemetry.io/otel/trace"
)

func (l *LoginLogic) Login(req *types.LoginReq) (*types.LoginResp, error) {
    // 创建 Span
    ctx, span := otel.Tracer("demo").Start(l.ctx, "Login")
    defer span.End()
    
    // 添加属性
    span.SetAttributes(
        attribute.String("username", req.Username),
    )
    
    // 业务逻辑...
    
    return resp, nil
}
```

## 8. 完整示例：电商微服务

### 8.1 服务拆分
```
- user-api      (用户 API 服务)
- user-rpc      (用户 RPC 服务)
- product-api   (商品 API 服务)
- product-rpc   (商品 RPC 服务)
- order-api     (订单 API 服务)
- order-rpc     (订单 RPC 服务)
```

### 8.2 订单服务调用用户和商品服务
```go
// order-api 调用 user-rpc 和 product-rpc
package logic

import (
    "context"
    "order/internal/svc"
    "order/internal/types"
    "user/userclient"
    "product/productclient"
)

type CreateOrderLogic struct {
    ctx    context.Context
    svcCtx *svc.ServiceContext
}

func (l *CreateOrderLogic) CreateOrder(req *types.CreateOrderReq) (*types.CreateOrderResp, error) {
    // 1. 验证用户
    userResp, err := l.svcCtx.UserRpc.GetUserInfo(l.ctx, &userclient.UserInfoReq{
        Id: req.UserID,
    })
    if err != nil {
        return nil, err
    }
    
    // 2. 获取商品信息
    productResp, err := l.svcCtx.ProductRpc.GetProductInfo(l.ctx, &productclient.ProductInfoReq{
        Id: req.ProductID,
    })
    if err != nil {
        return nil, err
    }
    
    // 3. 检查库存
    // ...
    
    // 4. 创建订单
    // ...
    
    return &types.CreateOrderResp{
        OrderID: 12345,
        Message: "Order created successfully",
    }, nil
}
```

## 9. 高频问题

### Q1: go-zero 和 Gin 有什么区别？
**答案**：
- **定位**：Gin 是 Web 框架，go-zero 是微服务框架
- **代码生成**：go-zero 提供 goctl 工具自动生成代码
- **服务治理**：go-zero 内置熔断、限流、负载均衡等
- **RPC 支持**：go-zero 天然支持 gRPC
- **适用场景**：Gin 适合单体应用，go-zero 适合微服务

### Q2: go-zero 如何实现服务熔断？
**答案**：
- 基于 Google SRE 的自适应熔断算法
- 统计请求成功率和响应时间
- 达到阈值时触发熔断
- 半开状态定期探测服务恢复

### Q3: go-zero 的限流策略？
**答案**：
- **令牌桶算法**：基于 Redis 的分布式限流
- **滑动窗口**：统计时间窗口内的请求数
- **支持多种粒度**：IP、用户、接口等

### Q4: go-zero 如何实现负载均衡？
**答案**：
- **P2C（默认）**：Power of Two Choices，随机选择两个节点，选择负载较低的
- **Round Robin**：轮询
- **Random**：随机
- **Consistent Hash**：一致性哈希

## 10. 最佳实践

### 10.1 项目结构
```
project/
├── api/              # API 服务
│   ├── etc/
│   ├── internal/
│   └── demo.api
├── rpc/              # RPC 服务
│   ├── etc/
│   ├── internal/
│   └── demo.proto
├── model/            # 数据模型
├── common/           # 公共代码
└── docker-compose.yml
```

### 10.2 错误处理
```go
// 定义错误码
const (
    ErrCodeInvalidParam = 400
    ErrCodeUnauthorized = 401
    ErrCodeNotFound     = 404
    ErrCodeInternal     = 500
)

// 统一响应格式
type Response struct {
    Code    int         `json:"code"`
    Message string      `json:"message"`
    Data    interface{} `json:"data,omitempty"`
}

// 返回错误
return nil, status.Error(codes.InvalidArgument, "invalid parameter")
```

### 10.3 配置管理
```yaml
# 使用环境变量
Name: demo-api
Host: ${HOST:0.0.0.0}
Port: ${PORT:8888}
Mysql:
  DataSource: ${MYSQL_DSN}
```

## 总结

go-zero 框架核心：
1. ✅ goctl 代码生成
2. ✅ API 定义和 RPC 支持
3. ✅ 服务治理（熔断、限流、负载均衡）
4. ✅ 服务注册与发现
5. ✅ 链路追踪和监控
6. ✅ 缓存管理
7. ✅ 中间件机制
8. ✅ 微服务最佳实践

**推荐学习**：阅读 go-zero 官方文档和示例项目。

