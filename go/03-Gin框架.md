# Gin 框架详解

> Gin 是最流行的 Go Web 框架之一，高性能、易用、功能丰富。

## 1. Gin 简介

### 1.1 特点
- **高性能**：基于 httprouter，性能是 martini 的 40 倍
- **中间件支持**：内置中间件，支持自定义
- **路由分组**：方便 API 版本管理
- **参数绑定**：自动绑定 JSON、XML、Form 等
- **参数验证**：集成 validator 库
- **错误管理**：完善的错误处理机制
- **渲染支持**：JSON、XML、HTML 等多种渲染方式

### 1.2 安装
```bash
go get -u github.com/gin-gonic/gin
```

### 1.3 Hello World
```go
package main

import "github.com/gin-gonic/gin"

func main() {
    // 创建默认引擎（包含 Logger 和 Recovery 中间件）
    r := gin.Default()
    
    // 定义路由
    r.GET("/ping", func(c *gin.Context) {
        c.JSON(200, gin.H{
            "message": "pong",
        })
    })
    
    // 启动服务（默认 :8080）
    r.Run()
}
```

## 2. 路由

### 2.1 基本路由
```go
r := gin.Default()

// HTTP 方法
r.GET("/get", getHandler)
r.POST("/post", postHandler)
r.PUT("/put", putHandler)
r.DELETE("/delete", deleteHandler)
r.PATCH("/patch", patchHandler)
r.HEAD("/head", headHandler)
r.OPTIONS("/options", optionsHandler)

// 任意方法
r.Any("/any", anyHandler)
```

### 2.2 路由参数
```go
// 路径参数
r.GET("/user/:id", func(c *gin.Context) {
    id := c.Param("id")
    c.JSON(200, gin.H{"id": id})
})

// 通配符
r.GET("/user/:id/*action", func(c *gin.Context) {
    id := c.Param("id")
    action := c.Param("action")
    c.JSON(200, gin.H{
        "id":     id,
        "action": action,
    })
})
// 访问: /user/123/profile/edit
// id = "123", action = "/profile/edit"
```

### 2.3 查询参数
```go
r.GET("/search", func(c *gin.Context) {
    // 获取查询参数
    keyword := c.Query("keyword")               // 不存在返回空字符串
    page := c.DefaultQuery("page", "1")         // 提供默认值
    limit, ok := c.GetQuery("limit")            // 检查是否存在
    
    c.JSON(200, gin.H{
        "keyword": keyword,
        "page":    page,
        "limit":   limit,
        "ok":      ok,
    })
})
// 访问: /search?keyword=go&page=2&limit=10
```

### 2.4 路由分组
```go
r := gin.Default()

// API v1 组
v1 := r.Group("/api/v1")
{
    v1.GET("/users", listUsers)
    v1.GET("/users/:id", getUser)
    v1.POST("/users", createUser)
    v1.PUT("/users/:id", updateUser)
    v1.DELETE("/users/:id", deleteUser)
}

// API v2 组
v2 := r.Group("/api/v2")
{
    v2.GET("/users", listUsersV2)
    // ...
}

// 嵌套分组
api := r.Group("/api")
{
    v1 := api.Group("/v1")
    {
        v1.GET("/users", listUsers)
    }
}
```

## 3. 参数绑定

### 3.1 绑定 JSON
```go
type Login struct {
    Username string `json:"username" binding:"required"`
    Password string `json:"password" binding:"required,min=6"`
}

r.POST("/login", func(c *gin.Context) {
    var login Login
    
    if err := c.ShouldBindJSON(&login); err != nil {
        c.JSON(400, gin.H{"error": err.Error()})
        return
    }
    
    c.JSON(200, gin.H{
        "username": login.Username,
        "status":   "logged in",
    })
})
```

### 3.2 绑定 Form
```go
type User struct {
    Name  string `form:"name" binding:"required"`
    Email string `form:"email" binding:"required,email"`
    Age   int    `form:"age" binding:"gte=0,lte=130"`
}

r.POST("/register", func(c *gin.Context) {
    var user User
    
    if err := c.ShouldBind(&user); err != nil {
        c.JSON(400, gin.H{"error": err.Error()})
        return
    }
    
    c.JSON(200, gin.H{"user": user})
})
```

### 3.3 绑定 URI
```go
type URI struct {
    ID int `uri:"id" binding:"required,gt=0"`
}

r.GET("/user/:id", func(c *gin.Context) {
    var uri URI
    
    if err := c.ShouldBindUri(&uri); err != nil {
        c.JSON(400, gin.H{"error": err.Error()})
        return
    }
    
    c.JSON(200, gin.H{"id": uri.ID})
})
```

### 3.4 绑定查询参数
```go
type Query struct {
    Page  int    `form:"page" binding:"required,gt=0"`
    Limit int    `form:"limit" binding:"required,gt=0,lte=100"`
    Sort  string `form:"sort" binding:"omitempty,oneof=asc desc"`
}

r.GET("/list", func(c *gin.Context) {
    var query Query
    
    if err := c.ShouldBindQuery(&query); err != nil {
        c.JSON(400, gin.H{"error": err.Error()})
        return
    }
    
    c.JSON(200, gin.H{"query": query})
})
```

### 3.5 参数验证标签
```go
type Product struct {
    Name  string  `binding:"required,min=3,max=100"`
    Price float64 `binding:"required,gt=0"`
    Stock int     `binding:"required,gte=0"`
    Email string  `binding:"omitempty,email"`
    URL   string  `binding:"omitempty,url"`
    Color string  `binding:"omitempty,oneof=red green blue"`
}

// 常用验证标签：
// required      必填
// omitempty     可选
// min=10        最小长度/值
// max=100       最大长度/值
// gt=0          大于
// gte=0         大于等于
// lt=100        小于
// lte=100       小于等于
// email         邮箱格式
// url           URL 格式
// oneof=a b c   枚举值
```

## 4. 中间件

### 4.1 使用内置中间件
```go
// 默认中间件（Logger + Recovery）
r := gin.Default()

// 无中间件
r := gin.New()

// 使用全局中间件
r.Use(gin.Logger())
r.Use(gin.Recovery())

// 自定义恢复中间件
r.Use(gin.CustomRecovery(func(c *gin.Context, err interface{}) {
    c.JSON(500, gin.H{"error": "Internal Server Error"})
}))
```

### 4.2 自定义中间件
```go
// 计时中间件
func Timer() gin.HandlerFunc {
    return func(c *gin.Context) {
        start := time.Now()
        
        // 处理请求
        c.Next()
        
        // 计算耗时
        duration := time.Since(start)
        fmt.Printf("Request took %v\n", duration)
    }
}

r.Use(Timer())
```

### 4.3 认证中间件
```go
func AuthRequired() gin.HandlerFunc {
    return func(c *gin.Context) {
        token := c.GetHeader("Authorization")
        
        if token == "" {
            c.JSON(401, gin.H{"error": "Unauthorized"})
            c.Abort()  // 阻止后续处理
            return
        }
        
        // 验证 token
        // ...
        
        c.Set("user_id", 123)  // 设置上下文数据
        c.Next()
    }
}

// 使用
r.GET("/profile", AuthRequired(), func(c *gin.Context) {
    userID := c.MustGet("user_id").(int)
    c.JSON(200, gin.H{"user_id": userID})
})
```

### 4.4 CORS 中间件
```go
func CORSMiddleware() gin.HandlerFunc {
    return func(c *gin.Context) {
        c.Writer.Header().Set("Access-Control-Allow-Origin", "*")
        c.Writer.Header().Set("Access-Control-Allow-Credentials", "true")
        c.Writer.Header().Set("Access-Control-Allow-Headers", "Content-Type, Authorization")
        c.Writer.Header().Set("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        
        if c.Request.Method == "OPTIONS" {
            c.AbortWithStatus(204)
            return
        }
        
        c.Next()
    }
}

r.Use(CORSMiddleware())
```

### 4.5 限流中间件
```go
import "golang.org/x/time/rate"

func RateLimitMiddleware(r rate.Limit, b int) gin.HandlerFunc {
    limiter := rate.NewLimiter(r, b)
    
    return func(c *gin.Context) {
        if !limiter.Allow() {
            c.JSON(429, gin.H{"error": "Too many requests"})
            c.Abort()
            return
        }
        c.Next()
    }
}

// 每秒 10 个请求，突发 20 个
r.Use(RateLimitMiddleware(10, 20))
```

### 4.6 路由级中间件
```go
// 单个路由
r.GET("/admin", AuthRequired(), adminHandler)

// 路由组
admin := r.Group("/admin")
admin.Use(AuthRequired())
{
    admin.GET("/users", listUsers)
    admin.POST("/users", createUser)
}
```

## 5. 响应

### 5.1 JSON 响应
```go
// 使用 gin.H（map[string]interface{}）
r.GET("/json", func(c *gin.Context) {
    c.JSON(200, gin.H{
        "message": "Hello",
        "code":    200,
    })
})

// 使用结构体
type Response struct {
    Code    int    `json:"code"`
    Message string `json:"message"`
}

r.GET("/struct", func(c *gin.Context) {
    c.JSON(200, Response{
        Code:    200,
        Message: "Success",
    })
})

// 美化 JSON
c.IndentedJSON(200, data)

// 安全 JSON（防止浏览器将 JSON 当做 HTML 执行）
c.SecureJSON(200, data)
```

### 5.2 XML 响应
```go
type User struct {
    XMLName xml.Name `xml:"user"`
    Name    string   `xml:"name"`
    Age     int      `xml:"age"`
}

r.GET("/xml", func(c *gin.Context) {
    c.XML(200, User{Name: "Alice", Age: 25})
})
```

### 5.3 HTML 响应
```go
// 加载模板
r.LoadHTMLGlob("templates/*")

// 渲染模板
r.GET("/index", func(c *gin.Context) {
    c.HTML(200, "index.html", gin.H{
        "title": "Home Page",
    })
})
```

### 5.4 文件响应
```go
// 返回文件
r.GET("/file", func(c *gin.Context) {
    c.File("./public/index.html")
})

// 文件下载
r.GET("/download", func(c *gin.Context) {
    c.FileAttachment("./public/data.csv", "data.csv")
})

// 静态文件服务
r.Static("/assets", "./public/assets")
r.StaticFile("/favicon.ico", "./public/favicon.ico")
```

### 5.4 重定向
```go
// HTTP 重定向
r.GET("/redirect", func(c *gin.Context) {
    c.Redirect(301, "https://google.com")
})

// 路由重定向
r.GET("/old", func(c *gin.Context) {
    c.Request.URL.Path = "/new"
    r.HandleContext(c)
})
```

## 6. 文件上传

### 6.1 单文件上传
```go
r.POST("/upload", func(c *gin.Context) {
    file, err := c.FormFile("file")
    if err != nil {
        c.JSON(400, gin.H{"error": err.Error()})
        return
    }
    
    // 保存文件
    dst := "./uploads/" + file.Filename
    if err := c.SaveUploadedFile(file, dst); err != nil {
        c.JSON(500, gin.H{"error": err.Error()})
        return
    }
    
    c.JSON(200, gin.H{
        "filename": file.Filename,
        "size":     file.Size,
    })
})
```

### 6.2 多文件上传
```go
r.POST("/upload-multiple", func(c *gin.Context) {
    form, err := c.MultipartForm()
    if err != nil {
        c.JSON(400, gin.H{"error": err.Error()})
        return
    }
    
    files := form.File["files"]
    
    for _, file := range files {
        dst := "./uploads/" + file.Filename
        c.SaveUploadedFile(file, dst)
    }
    
    c.JSON(200, gin.H{
        "count": len(files),
    })
})
```

## 7. 实战示例

### 7.1 RESTful API
```go
package main

import (
    "github.com/gin-gonic/gin"
    "net/http"
)

type User struct {
    ID    int    `json:"id"`
    Name  string `json:"name" binding:"required"`
    Email string `json:"email" binding:"required,email"`
}

var users = []User{
    {ID: 1, Name: "Alice", Email: "alice@example.com"},
    {ID: 2, Name: "Bob", Email: "bob@example.com"},
}

func main() {
    r := gin.Default()
    
    api := r.Group("/api/v1")
    {
        // 获取用户列表
        api.GET("/users", func(c *gin.Context) {
            c.JSON(http.StatusOK, gin.H{
                "code": 200,
                "data": users,
            })
        })
        
        // 获取单个用户
        api.GET("/users/:id", func(c *gin.Context) {
            id := c.Param("id")
            // 查找用户...
            c.JSON(http.StatusOK, gin.H{
                "code": 200,
                "data": users[0],
            })
        })
        
        // 创建用户
        api.POST("/users", func(c *gin.Context) {
            var user User
            if err := c.ShouldBindJSON(&user); err != nil {
                c.JSON(http.StatusBadRequest, gin.H{
                    "code":  400,
                    "error": err.Error(),
                })
                return
            }
            
            user.ID = len(users) + 1
            users = append(users, user)
            
            c.JSON(http.StatusCreated, gin.H{
                "code": 201,
                "data": user,
            })
        })
        
        // 更新用户
        api.PUT("/users/:id", func(c *gin.Context) {
            // 实现更新逻辑...
            c.JSON(http.StatusOK, gin.H{
                "code":    200,
                "message": "User updated",
            })
        })
        
        // 删除用户
        api.DELETE("/users/:id", func(c *gin.Context) {
            // 实现删除逻辑...
            c.JSON(http.StatusOK, gin.H{
                "code":    200,
                "message": "User deleted",
            })
        })
    }
    
    r.Run(":8080")
}
```

### 7.2 JWT 认证
```go
import (
    "github.com/dgrijalva/jwt-go"
    "time"
)

var jwtSecret = []byte("your-secret-key")

type Claims struct {
    UserID int `json:"user_id"`
    jwt.StandardClaims
}

// 生成 Token
func generateToken(userID int) (string, error) {
    claims := Claims{
        UserID: userID,
        StandardClaims: jwt.StandardClaims{
            ExpiresAt: time.Now().Add(24 * time.Hour).Unix(),
            IssuedAt:  time.Now().Unix(),
        },
    }
    
    token := jwt.NewWithClaims(jwt.SigningMethodHS256, claims)
    return token.SignedString(jwtSecret)
}

// 验证 Token
func JWTAuthMiddleware() gin.HandlerFunc {
    return func(c *gin.Context) {
        tokenString := c.GetHeader("Authorization")
        if tokenString == "" {
            c.JSON(401, gin.H{"error": "Unauthorized"})
            c.Abort()
            return
        }
        
        // 去掉 "Bearer " 前缀
        if len(tokenString) > 7 && tokenString[:7] == "Bearer " {
            tokenString = tokenString[7:]
        }
        
        claims := &Claims{}
        token, err := jwt.ParseWithClaims(tokenString, claims, func(token *jwt.Token) (interface{}, error) {
            return jwtSecret, nil
        })
        
        if err != nil || !token.Valid {
            c.JSON(401, gin.H{"error": "Invalid token"})
            c.Abort()
            return
        }
        
        c.Set("user_id", claims.UserID)
        c.Next()
    }
}

// 使用
r.POST("/login", func(c *gin.Context) {
    // 验证用户名密码...
    token, _ := generateToken(123)
    c.JSON(200, gin.H{"token": token})
})

r.GET("/profile", JWTAuthMiddleware(), func(c *gin.Context) {
    userID := c.MustGet("user_id").(int)
    c.JSON(200, gin.H{"user_id": userID})
})
```

## 8. 性能优化

### 8.1 发布模式
```go
// 设置为发布模式
gin.SetMode(gin.ReleaseMode)

// 或通过环境变量
// export GIN_MODE=release
```

### 8.2 禁用日志
```go
// 创建无日志引擎
r := gin.New()
r.Use(gin.Recovery())
```

### 8.3 使用连接池
```go
// 数据库连接池
db.SetMaxIdleConns(10)
db.SetMaxOpenConns(100)
db.SetConnMaxLifetime(time.Hour)
```

## 9. 高频问题

### Q1: Gin 的路由是如何实现的？
**答案**：
Gin 使用 httprouter 实现路由，基于前缀树（Radix Tree）结构：
- 每个 HTTP 方法对应一棵树
- 支持路径参数（:id）和通配符（*path）
- 时间复杂度 O(log n)，性能极高

### Q2: Gin 中间件的执行顺序？
**答案**：
- 全局中间件 → 路由组中间件 → 路由级中间件 → 处理函数
- c.Next() 执行下一个处理函数
- c.Abort() 阻止后续执行
- defer 在所有处理函数之后执行

### Q3: 如何在 Gin 中实现优雅关机？
**答案**：
```go
srv := &http.Server{
    Addr:    ":8080",
    Handler: r,
}

go func() {
    srv.ListenAndServe()
}()

quit := make(chan os.Signal, 1)
signal.Notify(quit, syscall.SIGINT, syscall.SIGTERM)
<-quit

ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
defer cancel()
srv.Shutdown(ctx)
```

## 总结

Gin 框架核心：
1. ✅ 高性能路由（httprouter）
2. ✅ 中间件机制
3. ✅ 参数绑定和验证
4. ✅ 多种响应格式
5. ✅ 路由分组
6. ✅ 文件上传/下载
7. ✅ 错误处理
8. ✅ JWT 认证

**推荐学习**：阅读 Gin 源码理解路由树和中间件实现。

