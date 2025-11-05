# Laravel 框架核心知识与面试宝典

> **适合人群**：准备 Laravel 面试的PHP开发者、需要深入理解 Laravel 框架底层原理的工程师
> 
> **学习目标**：掌握 Laravel 核心机制、设计模式、底层原理，能够应对各类面试场景

---

## 目录

- [第一部分：Laravel 核心架构](#第一部分laravel-核心架构)
- [第二部分：服务容器与依赖注入](#第二部分服务容器与依赖注入)
- [第三部分：中间件机制](#第三部分中间件机制)
- [第四部分：请求生命周期](#第四部分请求生命周期)
- [第五部分：路由系统](#第五部分路由系统)
- [第六部分：Eloquent ORM](#第六部分eloquent-orm)
- [第七部分：队列系统](#第七部分队列系统)
- [第八部分：缓存系统](#第八部分缓存系统)
- [第九部分：事件系统](#第九部分事件系统)
- [第十部分：门面模式](#第十部分门面模式)
- [第十一部分：高级面试题](#第十一部分高级面试题)

---

## 第一部分：Laravel 核心架构

### 1.1 Laravel 整体架构设计

#### 核心设计理念

Laravel 采用了以下核心设计理念：

1. **约定优于配置（Convention over Configuration）**
   - 合理的默认配置
   - 统一的目录结构
   - 标准化的命名规范

2. **依赖注入（Dependency Injection）**
   - 降低代码耦合
   - 提高可测试性
   - 实现控制反转（IoC）

3. **门面模式（Facade Pattern）**
   - 简化复杂接口
   - 提供静态访问方式
   - 保持代码优雅

4. **管道模式（Pipeline Pattern）**
   - 中间件实现
   - 请求处理流程
   - 可扩展的处理链

#### 架构分层

```
┌─────────────────────────────────────────┐
│           HTTP / Console Layer           │  路由、控制器、命令
├─────────────────────────────────────────┤
│          Application Layer               │  业务逻辑、服务类
├─────────────────────────────────────────┤
│          Domain Layer                    │  模型、仓储、值对象
├─────────────────────────────────────────┤
│          Infrastructure Layer            │  数据库、缓存、队列
├─────────────────────────────────────────┤
│          Framework Core                  │  容器、事件、管道
└─────────────────────────────────────────┘
```

### 1.2 目录结构深度解析

```
laravel-project/
├── app/                        # 应用核心代码
│   ├── Console/               # Artisan 命令
│   │   └── Kernel.php         # 命令调度内核
│   ├── Exceptions/            # 异常处理
│   │   └── Handler.php        # 全局异常处理器
│   ├── Http/                  # HTTP 层
│   │   ├── Controllers/       # 控制器
│   │   ├── Middleware/        # 中间件
│   │   └── Kernel.php         # HTTP 内核
│   ├── Models/                # Eloquent 模型
│   ├── Providers/             # 服务提供者
│   │   ├── AppServiceProvider.php      # 应用服务提供者
│   │   ├── AuthServiceProvider.php     # 认证服务提供者
│   │   ├── EventServiceProvider.php    # 事件服务提供者
│   │   └── RouteServiceProvider.php    # 路由服务提供者
│   └── Services/              # 业务服务类（自定义）
├── bootstrap/                  # 框架启动文件
│   ├── app.php                # 创建应用实例
│   └── cache/                 # 启动缓存文件
├── config/                     # 配置文件
│   ├── app.php                # 应用配置
│   ├── database.php           # 数据库配置
│   ├── cache.php              # 缓存配置
│   ├── queue.php              # 队列配置
│   └── services.php           # 第三方服务配置
├── database/                   # 数据库相关
│   ├── factories/             # 模型工厂
│   ├── migrations/            # 数据库迁移
│   └── seeders/               # 数据填充
├── public/                     # Web 服务器根目录
│   └── index.php              # 应用入口文件
├── resources/                  # 资源文件
│   ├── views/                 # 视图模板
│   ├── lang/                  # 语言包
│   └── js/css/                # 前端资源
├── routes/                     # 路由定义
│   ├── web.php                # Web 路由
│   ├── api.php                # API 路由
│   ├── console.php            # 命令行路由
│   └── channels.php           # 广播频道
├── storage/                    # 存储目录
│   ├── app/                   # 应用存储
│   ├── framework/             # 框架缓存
│   └── logs/                  # 日志文件
├── tests/                      # 测试文件
│   ├── Feature/               # 功能测试
│   └── Unit/                  # 单元测试
├── vendor/                     # Composer 依赖
├── .env                        # 环境配置
├── artisan                     # Artisan 命令行工具
└── composer.json               # Composer 配置
```

### 1.3 核心组件关系图

```
                    ┌──────────────────┐
                    │  Application     │
                    │  (容器实例)       │
                    └────────┬─────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
       ┌──────▼─────┐ ┌─────▼──────┐ ┌────▼─────┐
       │  HTTP      │ │  Console   │ │ Service  │
       │  Kernel    │ │  Kernel    │ │ Provider │
       └──────┬─────┘ └─────┬──────┘ └────┬─────┘
              │              │              │
       ┌──────▼─────────────┼──────────────▼─────┐
       │                    │                     │
┌──────▼────────┐    ┌─────▼──────┐    ┌────────▼────────┐
│  Middleware   │    │  Commands  │    │  Dependencies   │
│  Pipeline     │    │  Schedule  │    │  Bindings       │
└──────┬────────┘    └────────────┘    └─────────────────┘
       │
┌──────▼────────┐
│  Router       │
│  Controller   │
└───────────────┘
```

---

## 第二部分：服务容器与依赖注入

### 2.1 服务容器（Service Container）底层原理

#### 什么是服务容器？

Laravel 的服务容器是一个强大的依赖注入容器，用于管理类依赖和执行依赖注入。

#### 容器的核心功能

```php
// 1. 绑定（Binding）- 将抽象绑定到具体实现
$app->bind(UserRepositoryInterface::class, EloquentUserRepository::class);

// 2. 单例绑定（Singleton）- 确保全局唯一实例
$app->singleton(CacheManager::class, function ($app) {
    return new CacheManager($app['config']['cache']);
});

// 3. 实例绑定（Instance）- 绑定已存在的实例
$app->instance('config', $config);

// 4. 上下文绑定（Contextual Binding）- 根据使用场景绑定不同实现
$app->when(PhotoController::class)
    ->needs(FilesystemInterface::class)
    ->give(LocalFilesystem::class);

$app->when(VideoController::class)
    ->needs(FilesystemInterface::class)
    ->give(S3Filesystem::class);

// 5. 解析（Resolving）- 从容器中取出实例
$repository = $app->make(UserRepositoryInterface::class);
```

#### 容器源码分析

```php
// Illuminate\Container\Container 核心源码简化

class Container
{
    /**
     * 已注册的绑定
     */
    protected $bindings = [];
    
    /**
     * 已解析的单例实例
     */
    protected $instances = [];
    
    /**
     * 别名映射
     */
    protected $aliases = [];
    
    /**
     * 绑定一个接口到实现
     */
    public function bind($abstract, $concrete = null, $shared = false)
    {
        // 移除旧的绑定和实例
        $this->dropStaleInstances($abstract);
        
        // 如果没有提供具体实现，使用抽象本身
        if (is_null($concrete)) {
            $concrete = $abstract;
        }
        
        // 如果不是闭包，包装成闭包
        if (!$concrete instanceof Closure) {
            $concrete = $this->getClosure($abstract, $concrete);
        }
        
        // 存储绑定信息
        $this->bindings[$abstract] = compact('concrete', 'shared');
    }
    
    /**
     * 单例绑定
     */
    public function singleton($abstract, $concrete = null)
    {
        $this->bind($abstract, $concrete, true);
    }
    
    /**
     * 从容器中解析
     */
    public function make($abstract, array $parameters = [])
    {
        return $this->resolve($abstract, $parameters);
    }
    
    /**
     * 解析逻辑
     */
    protected function resolve($abstract, $parameters = [])
    {
        // 获取真实的类名（处理别名）
        $abstract = $this->getAlias($abstract);
        
        // 如果是单例且已经实例化，直接返回
        if (isset($this->instances[$abstract])) {
            return $this->instances[$abstract];
        }
        
        // 获取具体实现
        $concrete = $this->getConcrete($abstract);
        
        // 构建实例
        if ($this->isBuildable($concrete, $abstract)) {
            $object = $this->build($concrete, $parameters);
        } else {
            $object = $this->make($concrete, $parameters);
        }
        
        // 如果是单例，存储实例
        if ($this->isShared($abstract)) {
            $this->instances[$abstract] = $object;
        }
        
        return $object;
    }
    
    /**
     * 构建实例
     */
    public function build($concrete, array $parameters = [])
    {
        // 如果是闭包，直接调用
        if ($concrete instanceof Closure) {
            return $concrete($this, $parameters);
        }
        
        // 使用反射分析类
        $reflector = new ReflectionClass($concrete);
        
        // 检查是否可实例化
        if (!$reflector->isInstantiable()) {
            throw new BindingResolutionException("Target [$concrete] is not instantiable.");
        }
        
        // 获取构造函数
        $constructor = $reflector->getConstructor();
        
        // 如果没有构造函数，直接实例化
        if (is_null($constructor)) {
            return new $concrete;
        }
        
        // 获取构造函数参数
        $dependencies = $constructor->getParameters();
        
        // 解析依赖
        $instances = $this->resolveDependencies($dependencies, $parameters);
        
        // 实例化并返回
        return $reflector->newInstanceArgs($instances);
    }
    
    /**
     * 解析依赖
     */
    protected function resolveDependencies(array $dependencies, array $parameters)
    {
        $results = [];
        
        foreach ($dependencies as $dependency) {
            // 如果提供了具体参数，使用提供的参数
            if (array_key_exists($dependency->name, $parameters)) {
                $results[] = $parameters[$dependency->name];
                continue;
            }
            
            // 获取依赖的类型提示
            $class = $dependency->getClass();
            
            // 如果是类，从容器解析
            if ($class) {
                $results[] = $this->make($class->name);
            } 
            // 如果有默认值，使用默认值
            else if ($dependency->isDefaultValueAvailable()) {
                $results[] = $dependency->getDefaultValue();
            } 
            // 无法解析
            else {
                throw new BindingResolutionException("Unresolvable dependency resolving [$dependency].");
            }
        }
        
        return $results;
    }
}
```

### 2.2 依赖注入详解

#### 三种注入方式

**1. 构造函数注入（Constructor Injection）**

```php
class UserController extends Controller
{
    protected $users;
    
    // Laravel 自动解析依赖并注入
    public function __construct(UserRepository $users)
    {
        $this->users = $users;
    }
    
    public function index()
    {
        return $this->users->all();
    }
}
```

**2. 方法注入（Method Injection）**

```php
class UserController extends Controller
{
    // Laravel 在调用控制器方法时自动注入依赖
    public function store(Request $request, UserRepository $users)
    {
        $user = $users->create($request->all());
        return response()->json($user, 201);
    }
}
```

**3. 属性注入（Property Injection）**

```php
// 需要使用 @inject 注解（在 Blade 视图中）
@inject('metrics', 'App\Services\MetricsService')

<div>
    Total Users: {{ $metrics->users() }}
</div>
```

#### 自动依赖解析机制

Laravel 通过反射（Reflection）自动分析类的构造函数，解析类型提示，并从容器中获取依赖：

```php
// 示例：复杂的依赖关系
class OrderService
{
    public function __construct(
        UserRepository $userRepo,
        ProductRepository $productRepo,
        PaymentGateway $payment,
        NotificationService $notification,
        LoggerInterface $logger
    ) {
        // Laravel 自动解析并注入所有依赖
    }
}

// 使用时只需：
$orderService = app(OrderService::class);
// 或者
$orderService = resolve(OrderService::class);
```

### 2.3 服务提供者（Service Provider）

#### 什么是服务提供者？

服务提供者是 Laravel 应用启动的中心，负责绑定服务到容器、注册事件监听器、中间件等。

#### 服务提供者生命周期

```
Application 启动
    │
    ├─> 注册所有服务提供者（register 方法）
    │   ├─> AppServiceProvider::register()
    │   ├─> RouteServiceProvider::register()
    │   ├─> EventServiceProvider::register()
    │   └─> ... 其他提供者
    │
    ├─> 启动所有服务提供者（boot 方法）
    │   ├─> AppServiceProvider::boot()
    │   ├─> RouteServiceProvider::boot()  # 加载路由
    │   ├─> EventServiceProvider::boot()  # 注册事件
    │   └─> ... 其他提供者
    │
    └─> 应用就绪，开始处理请求
```

#### 自定义服务提供者示例

```php
namespace App\Providers;

use Illuminate\Support\ServiceProvider;
use App\Contracts\PaymentGatewayInterface;
use App\Services\StripePaymentGateway;
use App\Services\PayPalPaymentGateway;

class PaymentServiceProvider extends ServiceProvider
{
    /**
     * Register 方法：注册服务到容器
     * 在这个阶段，只进行绑定操作，不要使用其他服务
     */
    public function register()
    {
        // 单例绑定
        $this->app->singleton(PaymentGatewayInterface::class, function ($app) {
            $gateway = config('services.payment.default');
            
            return match($gateway) {
                'stripe' => new StripePaymentGateway(config('services.stripe')),
                'paypal' => new PayPalPaymentGateway(config('services.paypal')),
                default => throw new \Exception("Unsupported payment gateway: $gateway"),
            };
        });
        
        // 绑定配置
        $this->app->bind('payment.config', function ($app) {
            return $app['config']['services.payment'];
        });
    }
    
    /**
     * Boot 方法：启动服务
     * 在这个阶段，可以使用容器中的服务
     */
    public function boot()
    {
        // 发布配置文件
        $this->publishes([
            __DIR__.'/../../config/payment.php' => config_path('payment.php'),
        ], 'config');
        
        // 发布迁移文件
        $this->loadMigrationsFrom(__DIR__.'/../../database/migrations');
        
        // 注册路由
        $this->loadRoutesFrom(__DIR__.'/../../routes/payment.php');
        
        // 注册视图
        $this->loadViewsFrom(__DIR__.'/../../resources/views', 'payment');
        
        // 注册命令
        if ($this->app->runningInConsole()) {
            $this->commands([
                \App\Console\Commands\ProcessPayments::class,
            ]);
        }
    }
    
    /**
     * 提供的服务（可选）
     */
    public function provides()
    {
        return [PaymentGatewayInterface::class, 'payment.config'];
    }
}
```

#### 延迟加载服务提供者

```php
namespace App\Providers;

use Illuminate\Support\ServiceProvider;
use Illuminate\Contracts\Support\DeferrableProvider;

class RiakServiceProvider extends ServiceProvider implements DeferrableProvider
{
    /**
     * 延迟加载：只有在需要时才注册
     */
    public function register()
    {
        $this->app->singleton(Connection::class, function ($app) {
            return new Connection($app['config']['riak']);
        });
    }
    
    /**
     * 声明提供的服务
     */
    public function provides()
    {
        return [Connection::class];
    }
}
```

### 2.4 面试重点问题

**Q1: 解释 Laravel 的服务容器是如何工作的？**

**A1**: Laravel 服务容器是一个依赖注入容器，核心工作流程：
1. **绑定阶段**：通过 `bind`、`singleton` 等方法将接口或类名绑定到具体实现
2. **解析阶段**：通过 `make` 方法或自动注入触发解析
3. **反射分析**：使用 PHP 反射分析类的构造函数参数
4. **递归解析**：递归解析所有依赖项
5. **实例化**：创建实例并缓存（如果是单例）

关键特性：
- 自动依赖注入
- 支持接口绑定
- 单例模式支持
- 上下文绑定
- 方法调用注入

**Q2: bind() 和 singleton() 有什么区别？**

**A2**:
```php
// bind(): 每次解析都创建新实例
$app->bind(UserService::class);
$service1 = app(UserService::class); // 新实例
$service2 = app(UserService::class); // 又一个新实例
// $service1 !== $service2

// singleton(): 全局唯一实例
$app->singleton(CacheManager::class);
$cache1 = app(CacheManager::class); // 新实例
$cache2 = app(CacheManager::class); // 返回同一个实例
// $cache1 === $cache2
```

使用场景：
- **bind()**: 无状态服务、需要独立实例的类
- **singleton()**: 需要共享状态的服务（数据库连接、缓存管理器、配置管理器）

**Q3: 什么是上下文绑定？什么时候使用？**

**A3**: 上下文绑定允许根据使用场景为相同接口绑定不同实现：

```php
// 场景：不同控制器需要不同的存储驱动
$this->app->when(PhotoController::class)
    ->needs(StorageInterface::class)
    ->give(LocalStorage::class);

$this->app->when(VideoController::class)
    ->needs(StorageInterface::class)
    ->give(S3Storage::class);

// 使用场景：
// 1. 不同模块需要不同实现
// 2. 测试环境vs生产环境
// 3. 多租户系统（不同租户不同配置）
```

**Q4: 服务提供者的 register 和 boot 方法有什么区别？**

**A4**:

| 方面 | register() | boot() |
|-----|-----------|--------|
| **执行时机** | 所有提供者注册阶段 | 所有提供者注册完成后 |
| **可以做什么** | 只能绑定服务到容器 | 可以使用任何已注册的服务 |
| **依赖性** | 不能依赖其他服务 | 可以依赖任何服务 |
| **典型用途** | bind、singleton | 路由、事件、视图 composers |

```php
public function register()
{
    // ✅ 正确：绑定服务
    $this->app->singleton(Connection::class);
    
    // ❌ 错误：使用其他服务（可能还未注册）
    $users = app(UserRepository::class)->all(); // 危险！
}

public function boot()
{
    // ✅ 正确：可以使用任何服务
    $users = app(UserRepository::class)->all();
    
    // ✅ 正确：注册路由、事件等
    Route::middleware('web')->group(function () {
        // ...
    });
}
```

**Q5: 如何实现依赖注入的循环依赖检测？**

**A5**: Laravel 容器内部维护一个 `$buildStack` 来检测循环依赖：

```php
protected $buildStack = [];

protected function resolve($abstract)
{
    // 检测循环依赖
    if (isset($this->buildStack[$abstract])) {
        throw new CircularDependencyException("Circular dependency detected for [{$abstract}].");
    }
    
    $this->buildStack[$abstract] = true;
    
    try {
        $object = $this->build($abstract);
    } finally {
        unset($this->buildStack[$abstract]);
    }
    
    return $object;
}
```

示例循环依赖：
```php
class A {
    public function __construct(B $b) {}
}

class B {
    public function __construct(A $a) {} // 循环！
}

// 解决方案：使用 setter 注入或延迟注入
class B {
    protected $a;
    
    public function setA(A $a) {
        $this->a = $a;
    }
}
```

---

## 第三部分：中间件机制

### 3.1 中间件原理

#### 什么是中间件？

中间件是 HTTP 请求到达控制器之前（或之后）经过的"管道"，用于过滤、修改请求或响应。

#### 中间件执行流程

```
                请求进入
                   ↓
┌──────────────────────────────────┐
│  全局中间件（Global Middleware）   │  CheckForMaintenanceMode
│                                  │  ValidatePostSize
│                                  │  TrimStrings
└────────────┬─────────────────────┘  ConvertEmptyStringsToNull
             ↓
┌──────────────────────────────────┐
│  中间件组（Middleware Groups）     │  web组: StartSession, 
│                                  │  ShareErrorsFromSession,
│                                  │  VerifyCsrfToken,
│                                  │  SubstituteBindings
│                                  │
│                                  │  api组: Throttle, Bindings
└────────────┬─────────────────────┘
             ↓
┌──────────────────────────────────┐
│  路由中间件（Route Middleware）    │  auth, auth.basic,
│                                  │  cache.headers, can,
│                                  │  guest, password.confirm,
│                                  │  signed, throttle, verified
└────────────┬─────────────────────┘
             ↓
         控制器处理
             ↓
         生成响应
             ↓
┌──────────────────────────────────┐
│  中间件后置处理（After）           │  修改响应、记录日志
└──────────────────────────────────┘
             ↓
        返回给客户端
```

#### 中间件底层实现：Pipeline 模式

```php
// Illuminate\Pipeline\Pipeline 核心代码简化

class Pipeline
{
    /**
     * 通过管道传递的对象
     */
    protected $passable;
    
    /**
     * 管道数组（中间件列表）
     */
    protected $pipes = [];
    
    /**
     * 设置要传递的对象
     */
    public function send($passable)
    {
        $this->passable = $passable;
        return $this;
    }
    
    /**
     * 设置管道
     */
    public function through($pipes)
    {
        $this->pipes = is_array($pipes) ? $pipes : func_get_args();
        return $this;
    }
    
    /**
     * 执行管道
     */
    public function then(Closure $destination)
    {
        $pipeline = array_reduce(
            array_reverse($this->pipes),
            $this->carry(),
            $this->prepareDestination($destination)
        );
        
        return $pipeline($this->passable);
    }
    
    /**
     * 创建中间件调用链
     */
    protected function carry()
    {
        return function ($stack, $pipe) {
            return function ($passable) use ($stack, $pipe) {
                if (is_callable($pipe)) {
                    // 如果管道是闭包，直接调用
                    return $pipe($passable, $stack);
                } elseif (is_object($pipe)) {
                    // 如果是对象，调用 handle 方法
                    $parameters = [$passable, $stack];
                    return method_exists($pipe, $this->method)
                                ? $pipe->{$this->method}(...$parameters)
                                : $pipe(...$parameters);
                }
                
                // 如果是类名，从容器解析
                [$name, $parameters] = $this->parsePipeString($pipe);
                $pipe = $this->container->make($name);
                $parameters = array_merge([$passable, $stack], $parameters);
                
                return method_exists($pipe, $this->method)
                            ? $pipe->{$this->method}(...$parameters)
                            : $pipe(...$parameters);
            };
        };
    }
}
```

#### Pipeline 执行原理图解

假设有三个中间件：A、B、C

```php
// 简化的执行流程
$pipeline = function ($request) use ($middlewareC) {
    return $middlewareC->handle($request, function ($request) use ($middlewareB) {
        return $middlewareB->handle($request, function ($request) use ($middlewareA) {
            return $middlewareA->handle($request, function ($request) {
                // 最终的目标闭包（控制器）
                return $controller->handle($request);
            });
        });
    });
};

// 洋葱模型（Onion Model）
//         请求 →
//    ┌─────────────────┐
//    │   Middleware A   │
//    │  ┌───────────┐  │
//    │  │  Middleware B  │  │
//    │  │  ┌─────┐  │  │
//    │  │  │ Middleware C │  │  │
//    │  │  │ ┌─┐ │  │  │
//    │  │  │ │Controller│ │  │  │
//    │  │  │ └─┘ │  │  │
//    │  │  └─────┘  │  │
//    │  └───────────┘  │
//    └─────────────────┘
//         ← 响应
```

### 3.2 中间件类型详解

#### 1. 全局中间件（Global Middleware）

所有请求都会经过的中间件：

```php
// app/Http/Kernel.php

protected $middleware = [
    // 检查维护模式
    \App\Http\Middleware\CheckForMaintenanceMode::class,
    
    // 验证 POST 请求大小
    \Illuminate\Foundation\Http\Middleware\ValidatePostSize::class,
    
    // 修剪输入字符串
    \App\Http\Middleware\TrimStrings::class,
    
    // 空字符串转 null
    \Illuminate\Foundation\Http\Middleware\ConvertEmptyStringsToNull::class,
    
    // 信任代理
    \App\Http\Middleware\TrustProxies::class,
];
```

#### 2. 中间件组（Middleware Groups）

按用途分组的中间件：

```php
protected $middlewareGroups = [
    'web' => [
        \App\Http\Middleware\EncryptCookies::class,
        \Illuminate\Cookie\Middleware\AddQueuedCookiesToResponse::class,
        \Illuminate\Session\Middleware\StartSession::class,
        \Illuminate\View\Middleware\ShareErrorsFromSession::class,
        \App\Http\Middleware\VerifyCsrfToken::class,
        \Illuminate\Routing\Middleware\SubstituteBindings::class,
    ],

    'api' => [
        'throttle:api',
        \Illuminate\Routing\Middleware\SubstituteBindings::class,
    ],
];
```

#### 3. 路由中间件（Route Middleware）

可以分配给特定路由的中间件：

```php
protected $routeMiddleware = [
    'auth' => \App\Http\Middleware\Authenticate::class,
    'auth.basic' => \Illuminate\Auth\Middleware\AuthenticateWithBasicAuth::class,
    'cache.headers' => \Illuminate\Http\Middleware\SetCacheHeaders::class,
    'can' => \Illuminate\Auth\Middleware\Authorize::class,
    'guest' => \App\Http\Middleware\RedirectIfAuthenticated::class,
    'password.confirm' => \Illuminate\Auth\Middleware\RequirePassword::class,
    'signed' => \Illuminate\Routing\Middleware\ValidateSignature::class,
    'throttle' => \Illuminate\Routing\Middleware\ThrottleRequests::class,
    'verified' => \Illuminate\Auth\Middleware\EnsureEmailIsVerified::class,
];
```

### 3.3 自定义中间件示例

#### 示例1：请求日志中间件

```php
namespace App\Http\Middleware;

use Closure;
use Illuminate\Support\Facades\Log;

class LogRequests
{
    /**
     * 处理传入请求
     */
    public function handle($request, Closure $next)
    {
        $startTime = microtime(true);
        
        // 记录请求信息
        Log::info('Request started', [
            'url' => $request->fullUrl(),
            'method' => $request->method(),
            'ip' => $request->ip(),
            'user_agent' => $request->userAgent(),
        ]);
        
        // 继续请求
        $response = $next($request);
        
        // 记录响应信息
        $duration = microtime(true) - $startTime;
        Log::info('Request completed', [
            'url' => $request->fullUrl(),
            'status' => $response->getStatusCode(),
            'duration' => round($duration * 1000, 2) . 'ms',
        ]);
        
        return $response;
    }
}
```

#### 示例2：API 版本控制中间件

```php
namespace App\Http\Middleware;

use Closure;

class ApiVersion
{
    /**
     * 处理传入请求
     */
    public function handle($request, Closure $next, $version)
    {
        // 设置 API 版本到请求属性
        $request->attributes->set('api_version', $version);
        
        // 设置响应头
        $response = $next($request);
        $response->headers->set('X-API-Version', $version);
        
        return $response;
    }
}

// 使用
Route::prefix('api/v1')
    ->middleware('api.version:v1')
    ->group(function () {
        Route::get('/users', [UserController::class, 'index']);
    });
```

#### 示例3：CORS 中间件

```php
namespace App\Http\Middleware;

use Closure;

class Cors
{
    /**
     * 处理传入请求
     */
    public function handle($request, Closure $next)
    {
        // 处理预检请求
        if ($request->isMethod('OPTIONS')) {
            return response('', 200)
                ->header('Access-Control-Allow-Origin', '*')
                ->header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
                ->header('Access-Control-Allow-Headers', 'Content-Type, Authorization');
        }
        
        // 处理实际请求
        $response = $next($request);
        
        return $response
            ->header('Access-Control-Allow-Origin', '*')
            ->header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
            ->header('Access-Control-Allow-Headers', 'Content-Type, Authorization');
    }
}
```

#### 示例4：终止中间件（Terminable Middleware）

```php
namespace App\Http\Middleware;

use Closure;

class ProcessStatistics
{
    /**
     * 处理传入请求
     */
    public function handle($request, Closure $next)
    {
        return $next($request);
    }
    
    /**
     * 在响应发送到浏览器后执行
     */
    public function terminate($request, $response)
    {
        // 响应已经发送，用户不会等待
        // 适合执行耗时操作：统计、日志、清理等
        
        // 记录统计信息
        \DB::table('request_logs')->insert([
            'url' => $request->fullUrl(),
            'method' => $request->method(),
            'status' => $response->getStatusCode(),
            'user_id' => auth()->id(),
            'created_at' => now(),
        ]);
        
        // 发送通知（异步）
        if ($response->getStatusCode() >= 500) {
            // 通知管理员服务器错误
        }
    }
}
```

### 3.4 中间件优先级

Laravel 8+ 支持定义中间件优先级：

```php
// app/Http/Kernel.php

protected $middlewarePriority = [
    \Illuminate\Foundation\Http\Middleware\HandlePrecognitiveRequests::class,
    \Illuminate\Cookie\Middleware\EncryptCookies::class,
    \Illuminate\Session\Middleware\StartSession::class,
    \Illuminate\View\Middleware\ShareErrorsFromSession::class,
    \Illuminate\Contracts\Auth\Middleware\AuthenticatesRequests::class,
    \Illuminate\Routing\Middleware\ThrottleRequests::class,
    \Illuminate\Routing\Middleware\ThrottleRequestsWithRedis::class,
    \Illuminate\Session\Middleware\AuthenticateSession::class,
    \Illuminate\Routing\Middleware\SubstituteBindings::class,
    \Illuminate\Auth\Middleware\Authorize::class,
];
```

### 3.5 中间件面试题

**Q1: 中间件的前置操作和后置操作如何实现？**

**A1**:

```php
// 前置操作（Before Middleware）
public function handle($request, Closure $next)
{
    // 在请求处理之前执行
    $request->merge(['start_time' => microtime(true)]);
    
    $response = $next($request);  // 处理请求
    
    // 响应已生成，但还未发送
    return $response;
}

// 后置操作（After Middleware）
public function handle($request, Closure $next)
{
    $response = $next($request);  // 先处理请求
    
    // 在响应生成后执行
    $response->headers->set('X-Processing-Time', microtime(true) - $request->start_time);
    
    return $response;
}

// 终止操作（Terminate Middleware）
public function terminate($request, $response)
{
    // 响应已发送给用户后执行
    // 用户不会等待这里的操作
    \Log::info('Request processed', [
        'url' => $request->fullUrl(),
        'time' => microtime(true) - $request->start_time,
    ]);
}
```

**Q2: 如何在中间件中跳过后续中间件和控制器？**

**A2**:

```php
public function handle($request, Closure $next)
{
    // 条件检查
    if (!$this->checkCondition($request)) {
        // 直接返回响应，跳过后续处理
        return response()->json([
            'error' => 'Unauthorized'
        ], 403);
    }
    
    return $next($request);
}

// 示例：维护模式中间件
public function handle($request, Closure $next)
{
    if (app()->isDownForMaintenance()) {
        return response()->view('errors.503', [], 503);
    }
    
    return $next($request);
}
```

**Q3: 中间件如何传递参数？**

**A3**:

```php
// 定义中间件
class RoleMiddleware
{
    public function handle($request, Closure $next, $role, $permission = null)
    {
        if (!auth()->check()) {
            return redirect('login');
        }
        
        if (!auth()->user()->hasRole($role)) {
            abort(403, 'Unauthorized');
        }
        
        if ($permission && !auth()->user()->can($permission)) {
            abort(403, 'Unauthorized');
        }
        
        return $next($request);
    }
}

// 使用中间件（多种方式）
// 方式1：单个参数
Route::get('/admin', function () {
    //
})->middleware('role:admin');

// 方式2：多个参数
Route::get('/admin/users', function () {
    //
})->middleware('role:admin,manage-users');

// 方式3：数组形式
Route::group(['middleware' => ['role:admin,manage-users']], function () {
    Route::get('/users', [UserController::class, 'index']);
});
```

**Q4: 解释 Laravel 的"洋葱模型"？**

**A4**: 洋葱模型描述了请求和响应穿过中间件层的过程：

```
请求流程（从外到内）：
Request → MiddlewareA → MiddlewareB → MiddlewareC → Controller

响应流程（从内到外）：
Controller → MiddlewareC → MiddlewareB → MiddlewareA → Response

┌─────────────────────────────────┐
│      Middleware A (外层)         │
│  ┌─────────────────────────┐   │
│  │   Middleware B (中层)    │   │
│  │  ┌─────────────────┐   │   │
│  │  │ Middleware C    │   │   │
│  │  │    (内层)       │   │   │
│  │  │  ┌─────────┐  │   │   │
│  │  │  │Controller│  │   │   │
│  │  │  └─────────┘  │   │   │
│  │  └─────────────────┘   │   │
│  └─────────────────────────┘   │
└─────────────────────────────────┘
```

关键点：
- 请求先经过外层中间件，最后到达控制器
- 响应先经过内层中间件，最后到达外层
- 每个中间件可以在请求前和响应后执行操作
- 类似俄罗斯套娃或洋葱结构

**Q5: 如何实现条件中间件？**

**A5**:

```php
// 方式1：在中间件内部判断
class CheckUserType
{
    public function handle($request, Closure $next)
    {
        if ($request->routeIs('api.*')) {
            // API 路由的逻辑
            if (!$request->bearerToken()) {
                return response()->json(['error' => 'Unauthorized'], 401);
            }
        } else {
            // Web 路由的逻辑
            if (!auth()->check()) {
                return redirect('login');
            }
        }
        
        return $next($request);
    }
}

// 方式2：动态添加中间件
// 在 RouteServiceProvider 或控制器构造函数中
public function __construct()
{
    if (request()->is('admin/*')) {
        $this->middleware('auth');
        $this->middleware('role:admin');
    }
}

// 方式3：使用中间件参数
Route::get('/posts/{post}', function (Post $post) {
    //
})->middleware('cache.headers:public;max_age=600');

// 方式4：使用闭包中间件
Route::get('/profile', function () {
    //
})->middleware(function ($request, $next) {
    if ($request->user()->isAdmin()) {
        return redirect('admin/dashboard');
    }
    
    return $next($request);
});
```

---

## 第四部分：请求生命周期

### 4.1 Laravel 请求完整生命周期

```
HTTP 请求
    ↓
1. 入口文件 (public/index.php)
    ↓
2. 加载 Composer 自动加载器
    ↓
3. 获取 Laravel 应用实例 (bootstrap/app.php)
    ↓
4. 创建 HTTP Kernel / Console Kernel
    ↓
5. 捕获请求 (Illuminate\Http\Request::capture())
    ↓
6. HTTP Kernel 处理请求
    │
    ├─> 6.1 引导应用 (Bootstrap)
    │   ├─> 加载环境变量 (.env)
    │   ├─> 加载配置文件 (config/*)
    │   ├─> 配置错误处理
    │   ├─> 注册 Facades
    │   ├─> 注册服务提供者
    │   └─> 启动服务提供者 (boot)
    │
    ├─> 6.2 通过中间件管道
    │   ├─> 全局中间件
    │   ├─> 中间件组 (web/api)
    │   └─> 路由中间件
    │
    ├─> 6.3 路由分发
    │   ├─> 匹配路由
    │   ├─> 路由模型绑定
    │   └─> 解析控制器
    │
    ├─> 6.4 执行控制器
    │   ├─> 依赖注入
    │   ├─> 表单验证
    │   └─> 业务逻辑处理
    │
    └─> 6.5 生成响应
        ├─> 控制器返回
        ├─> 视图渲染/JSON序列化
        └─> 响应对象创建
    ↓
7. 响应通过中间件返回
    ↓
8. 发送响应给客户端
    ↓
9. 终止中间件执行 (terminate)
    ↓
10. 应用终止
```

### 4.2 引导过程详解

#### Bootstrap 阶段核心类

```php
// Illuminate\Foundation\Http\Kernel::$bootstrappers

protected $bootstrappers = [
    // 1. 加载环境变量
    \Illuminate\Foundation\Bootstrap\LoadEnvironmentVariables::class,
    
    // 2. 加载配置
    \Illuminate\Foundation\Bootstrap\LoadConfiguration::class,
    
    // 3. 配置异常处理
    \Illuminate\Foundation\Bootstrap\HandleExceptions::class,
    
    // 4. 注册 Facades
    \Illuminate\Foundation\Bootstrap\RegisterFacades::class,
    
    // 5. 注册服务提供者
    \Illuminate\Foundation\Bootstrap\RegisterProviders::class,
    
    // 6. 启动服务
    \Illuminate\Foundation\Bootstrap\BootProviders::class,
];
```

#### 详细引导流程

**1. 加载环境变量**

```php
// LoadEnvironmentVariables::bootstrap()

public function bootstrap(Application $app)
{
    if ($app->configurationIsCached()) {
        return;  // 配置已缓存，跳过
    }
    
    try {
        (new Dotenv($app->environmentPath(), $app->environmentFile()))->load();
    } catch (InvalidPathException $e) {
        // .env 文件不存在
    }
}
```

**2. 加载配置文件**

```php
// LoadConfiguration::bootstrap()

public function bootstrap(Application $app)
{
    $items = [];
    
    // 如果配置已缓存，直接加载
    if (file_exists($cached = $app->getCachedConfigPath())) {
        $items = require $cached;
        $loadedFromCache = true;
    }
    
    // 否则加载所有配置文件
    $app->instance('config', $config = new Repository($items));
    
    if (!isset($loadedFromCache)) {
        $this->loadConfigurationFiles($app, $config);
    }
    
    // 设置时区
    date_default_timezone_set($config->get('app.timezone', 'UTC'));
    
    // 设置字符编码
    mb_internal_encoding('UTF-8');
}
```

**3. 注册服务提供者**

```php
// RegisterProviders::bootstrap()

public function bootstrap(Application $app)
{
    $app->registerConfiguredProviders();
}

// Application::registerConfiguredProviders()

public function registerConfiguredProviders()
{
    $providers = Collection::make($this->config['app.providers'])
        ->partition(function ($provider) {
            return strpos($provider, 'Illuminate\\') === 0;
        });
    
    // 先注册 Illuminate 提供者
    $providers->splice(1, 0, [$this->make(PackageManifest::class)->providers()]);
    
    // 注册所有提供者
    (new ProviderRepository($this, new Filesystem, $this->getCachedServicesPath()))
        ->load($providers->collapse()->toArray());
}
```

**4. 启动服务提供者**

```php
// BootProviders::bootstrap()

public function bootstrap(Application $app)
{
    $app->boot();
}

// Application::boot()

public function boot()
{
    if ($this->isBooted()) {
        return;
    }
    
    // 触发启动回调
    $this->fireAppCallbacks($this->bootingCallbacks);
    
    // 调用所有服务提供者的 boot 方法
    array_walk($this->serviceProviders, function ($provider) {
        $this->bootProvider($provider);
    });
    
    $this->booted = true;
    
    // 触发启动完成回调
    $this->fireAppCallbacks($this->bootedCallbacks);
}
```

### 4.3 路由分发流程

#### Router 核心代码

```php
// Illuminate\Routing\Router::dispatch()

public function dispatch(Request $request)
{
    $this->currentRequest = $request;
    
    return $this->dispatchToRoute($request);
}

protected function dispatchToRoute(Request $request)
{
    // 1. 查找匹配的路由
    return $this->runRoute($request, $this->findRoute($request));
}

protected function findRoute($request)
{
    // 从路由集合中查找匹配的路由
    $route = $this->routes->match($request);
    
    $this->container->instance(Route::class, $route);
    
    return $route;
}

protected function runRoute(Request $request, Route $route)
{
    $request->setRouteResolver(function () use ($route) {
        return $route;
    });
    
    $this->events->dispatch(new RouteMatched($route, $request));
    
    // 2. 通过路由中间件
    return $this->prepareResponse(
        $request,
        $this->runRouteWithinStack($route, $request)
    );
}

protected function runRouteWithinStack(Route $route, Request $request)
{
    // 收集路由中间件
    $middleware = $this->gatherRouteMiddleware($route);
    
    // 3. 执行路由（通过中间件管道）
    return (new Pipeline($this->container))
        ->send($request)
        ->through($middleware)
        ->then(function ($request) use ($route) {
            return $this->prepareResponse(
                $request, $route->run()
            );
        });
}
```

#### Route 执行

```php
// Illuminate\Routing\Route::run()

public function run()
{
    $this->container = $this->container ?: new Container;
    
    try {
        if ($this->isControllerAction()) {
            return $this->runController();
        }
        
        return $this->runCallable();
    } catch (HttpResponseException $e) {
        return $e->getResponse();
    }
}

protected function runController()
{
    return $this->controllerDispatcher()->dispatch(
        $this, $this->getController(), $this->getControllerMethod()
    );
}
```

### 4.4 控制器分发

```php
// Illuminate\Routing\ControllerDispatcher::dispatch()

public function dispatch(Route $route, $controller, $method)
{
    // 1. 解析方法参数
    $parameters = $this->resolveClassMethodDependencies(
        $route->parametersWithoutNulls(), $controller, $method
    );
    
    // 2. 如果控制器有中间件，执行
    if (method_exists($controller, 'callAction')) {
        return $controller->callAction($method, $parameters);
    }
    
    // 3. 直接调用方法
    return $controller->{$method}(...array_values($parameters));
}
```

### 4.5 响应处理

```php
// Illuminate\Routing\Router::prepareResponse()

public function prepareResponse($request, $response)
{
    return static::toResponse($request, $response);
}

public static function toResponse($request, $response)
{
    // 1. 已经是响应对象，直接返回
    if ($response instanceof Responsable) {
        $response = $response->toResponse($request);
    }
    
    // 2. 不是响应对象，创建响应
    if (!$response instanceof SymfonyResponse) {
        $response = new Response($response);
    }
    
    // 3. 准备响应（设置头部等）
    return $response->prepare($request);
}
```

### 4.6 生命周期面试题

**Q1: 详细描述 Laravel 的请求生命周期？**

**A1**: 
完整流程分为10个阶段：

1. **入口阶段**：请求到达 `public/index.php`
2. **自动加载**：加载 Composer 自动加载器
3. **应用实例**：从 `bootstrap/app.php` 获取 Application 实例
4. **内核创建**：创建 HTTP Kernel 或 Console Kernel
5. **捕获请求**：将全局请求封装为 Request 对象
6. **引导应用**：
   - 加载 .env 环境变量
   - 加载配置文件
   - 注册异常处理
   - 注册 Facades
   - 注册并启动服务提供者
7. **中间件处理**：请求通过全局、组、路由中间件
8. **路由分发**：匹配路由并分发到控制器
9. **执行控制器**：依赖注入、验证、业务逻辑
10. **返回响应**：生成响应、通过中间件返回、发送给客户端、执行终止中间件

**Q2: 服务提供者的 register 和 boot 什么时候被调用？**

**A2**:

调用时机：
```
Application 启动
    ↓
Bootstrap 阶段
    ↓
1. RegisterProviders::bootstrap()
    ├─> 调用所有服务提供者的 register() 方法
    │   ├─> AppServiceProvider::register()
    │   ├─> RouteServiceProvider::register()
    │   └─> ... 其他提供者的 register()
    ↓
2. BootProviders::bootstrap()
    └─> 调用所有服务提供者的 boot() 方法
        ├─> AppServiceProvider::boot()
        ├─> RouteServiceProvider::boot()  # 这里加载路由
        └─> ... 其他提供者的 boot()
```

关键点：
- 所有 `register` 都执行完后，才开始执行 `boot`
- 在 `boot` 中可以安全使用任何服务
- 路由是在 `RouteServiceProvider::boot()` 中加载的

**Q3: Laravel 如何实现路由缓存，对性能有什么影响？**

**A3**:

**缓存命令**：
```bash
# 生成路由缓存
php artisan route:cache

# 清除路由缓存
php artisan route:clear
```

**实现原理**：
```php
// 生成缓存时
$routes = $router->getRoutes();
file_put_contents(
    $app->getCachedRoutesPath(),
    '<?php return '.var_export($routes, true).';'
);

// 加载缓存时
if (file_exists($cached = $app->getCachedRoutesPath())) {
    $routes = require $cached;
    $router->setRoutes($routes);
    return;  // 跳过路由文件加载
}
```

**性能影响**：
- ✅ **优势**：跳过路由文件的解析，大幅提升启动速度（尤其是大型应用）
- ⚠️ **限制**：不支持闭包路由（闭包无法序列化）
- 📊 **数据**：通常可减少 20-50% 的启动时间

**使用场景**：
- ✅ 生产环境：强烈推荐
- ❌ 开发环境：不推荐（每次修改路由需要重新缓存）

**Q4: 中间件的执行顺序是如何确定的？**

**A4**:

执行顺序：
```
1. 全局中间件（$middleware 数组顺序）
    ↓
2. 中间件组（$middlewareGroups 中的顺序）
    ↓
3. 路由中间件（路由定义的顺序）
    ↓
4. 控制器中间件（构造函数中定义的顺序）
```

**优先级控制**（Laravel 8+）：
```php
protected $middlewarePriority = [
    \Illuminate\Foundation\Http\Middleware\HandlePrecognitiveRequests::class,
    \Illuminate\Cookie\Middleware\EncryptCookies::class,
    \Illuminate\Session\Middleware\StartSession::class,
    // ... 按优先级排序
];
```

**示例**：
```php
// 这些中间件会按什么顺序执行？
Route::get('/test')
    ->middleware(['web', 'auth', 'verified'])
    ->group(function () {
        Route::get('/profile', function () {
            //
        })->middleware('throttle:60,1');
    });

// 执行顺序：
// 1. 全局中间件（如 TrimStrings）
// 2. web 组中间件（StartSession, VerifyCsrfToken 等）
// 3. auth 中间件
// 4. verified 中间件
// 5. throttle 中间件
// 6. 控制器逻辑
// 7. 反向返回（洋葱模型）
```

**Q5: Laravel 如何处理异常？**

**A5**:

**异常处理流程**：

```
异常抛出
    ↓
1. 被 HandleExceptions 中间件捕获
    ↓
2. 转发到 ExceptionHandler
    ↓
3. ExceptionHandler::report() - 记录异常
    │   ├─> 写入日志
    │   ├─> 发送到监控服务（Sentry, Bugsnag）
    │   └─> 通知管理员
    ↓
4. ExceptionHandler::render() - 渲染响应
    │   ├─> HTTP 异常 → HTTP 响应
    │   ├─> 验证异常 → 422 响应
    │   ├─> 认证异常 → 重定向登录
    │   └─> 其他异常 → 500 错误页面
    ↓
5. 返回响应给用户
```

**自定义异常处理**：

```php
// app/Exceptions/Handler.php

class Handler extends ExceptionHandler
{
    /**
     * 不需要报告的异常类型
     */
    protected $dontReport = [
        \Illuminate\Auth\AuthenticationException::class,
        \Illuminate\Validation\ValidationException::class,
    ];
    
    /**
     * 报告异常
     */
    public function report(Throwable $exception)
    {
        // 自定义报告逻辑
        if ($exception instanceof CustomException) {
            // 发送通知
            \Notification::route('slack', config('logging.slack'))
                ->notify(new ExceptionOccurred($exception));
        }
        
        parent::report($exception);
    }
    
    /**
     * 渲染异常为 HTTP 响应
     */
    public function render($request, Throwable $exception)
    {
        // API 请求返回 JSON
        if ($request->expectsJson()) {
            return response()->json([
                'error' => $exception->getMessage(),
                'trace' => config('app.debug') ? $exception->getTrace() : null,
            ], $this->getStatusCode($exception));
        }
        
        return parent::render($request, $exception);
    }
}
```

---

## 第五部分：路由系统

### 5.1 路由注册与解析

#### 路由定义方式

```php
// 1. 基础路由
Route::get('/users', [UserController::class, 'index']);
Route::post('/users', [UserController::class, 'store']);
Route::put('/users/{id}', [UserController::class, 'update']);
Route::delete('/users/{id}', [UserController::class, 'destroy']);

// 2. 闭包路由
Route::get('/hello', function () {
    return 'Hello World';
});

// 3. 路由参数
Route::get('/users/{id}', function ($id) {
    return "User: $id";
});

// 可选参数
Route::get('/users/{id?}', function ($id = null) {
    return $id ? "User: $id" : "All users";
});

// 正则约束
Route::get('/users/{id}', function ($id) {
    //
})->where('id', '[0-9]+');

Route::get('/posts/{slug}', function ($slug) {
    //
})->where('slug', '[A-Za-z]+');

// 多个约束
Route::get('/users/{id}/posts/{post}', function ($id, $post) {
    //
})->where(['id' => '[0-9]+', 'post' => '[0-9]+']);

// 4. 命名路由
Route::get('/user/profile', [UserController::class, 'show'])->name('profile');

// 生成 URL
$url = route('profile');
$url = route('profile', ['id' => 1]); // 带参数

// 5. 路由组
Route::prefix('admin')
    ->middleware(['auth', 'admin'])
    ->name('admin.')
    ->group(function () {
        Route::get('/dashboard', [AdminController::class, 'dashboard'])->name('dashboard');
        Route::resource('users', UserController::class);
    });

// 6. 资源路由
Route::resource('photos', PhotoController::class);
/*
生成的路由：
GET       /photos               index   photos.index
GET       /photos/create        create  photos.create
POST      /photos               store   photos.store
GET       /photos/{photo}       show    photos.show
GET       /photos/{photo}/edit  edit    photos.edit
PUT/PATCH /photos/{photo}       update  photos.update
DELETE    /photos/{photo}       destroy photos.destroy
*/

// 部分资源路由
Route::resource('photos', PhotoController::class)->only(['index', 'show']);
Route::resource('photos', PhotoController::class)->except(['create', 'store']);

// API 资源路由（没有 create 和 edit）
Route::apiResource('photos', PhotoController::class);

// 7. 路由模型绑定
Route::get('/users/{user}', function (User $user) {
    return $user->email; // 自动查询数据库
});

// 自定义绑定键
Route::get('/posts/{post:slug}', function (Post $post) {
    return $post;
});

// 8. 回退路由
Route::fallback(function () {
    return response()->view('errors.404', [], 404);
});
```

#### 路由注册底层原理

```php
// Illuminate\Routing\Router::get()

public function get($uri, $action = null)
{
    return $this->addRoute(['GET', 'HEAD'], $uri, $action);
}

public function post($uri, $action = null)
{
    return $this->addRoute('POST', $uri, $action);
}

protected function addRoute($methods, $uri, $action)
{
    // 创建路由对象
    return $this->routes->add($this->createRoute($methods, $uri, $action));
}

protected function createRoute($methods, $uri, $action)
{
    // 如果是控制器动作，解析
    if ($this->actionReferencesController($action)) {
        $action = $this->convertToControllerAction($action);
    }
    
    // 创建 Route 实例
    $route = $this->newRoute(
        $methods, $this->prefix($uri), $action
    );
    
    // 应用路由组的属性
    if ($this->hasGroupStack()) {
        $this->mergeGroupAttributesIntoRoute($route);
    }
    
    $this->addWhereClausesToRoute($route);
    
    return $route;
}
```

### 5.2 路由匹配机制

#### RouteCollection 源码

```php
// Illuminate\Routing\RouteCollection::match()

public function match(Request $request)
{
    // 先按方法查找候选路由
    $routes = $this->get($request->getMethod());
    
    // 匹配路由
    $route = $this->matchAgainstRoutes($routes, $request);
    
    if (!is_null($route)) {
        return $route->bind($request);
    }
    
    // 检查其他方法是否有匹配（用于返回 405 错误）
    $others = $this->checkForAlternateVerbs($request);
    
    if (count($others) > 0) {
        return $this->getRouteForMethods($request, $others);
    }
    
    throw new NotFoundHttpException;
}

protected function matchAgainstRoutes(array $routes, $request, $includingMethod = true)
{
    [$fallbacks, $routes] = collect($routes)->partition(function ($route) {
        return $route->isFallback;
    });
    
    // 优先匹配普通路由
    return $routes->merge($fallbacks)->first(function ($route) use ($request, $includingMethod) {
        return $route->matches($request, $includingMethod);
    });
}
```

#### Route 匹配逻辑

```php
// Illuminate\Routing\Route::matches()

public function matches(Request $request, $includingMethod = true)
{
    $this->compileRoute();
    
    foreach ($this->getValidators() as $validator) {
        if (!$includingMethod && $validator instanceof MethodValidator) {
            continue;
        }
        
        if (!$validator->matches($this, $request)) {
            return false;
        }
    }
    
    return true;
}

protected function getValidators()
{
    if (isset($this->validators)) {
        return $this->validators;
    }
    
    return $this->validators = [
        new UriValidator,      // URI 匹配
        new MethodValidator,   // HTTP 方法匹配
        new SchemeValidator,   // 协议匹配（http/https）
        new HostValidator,     // 域名匹配
    ];
}
```

### 5.3 路由参数绑定

#### 隐式绑定

```php
// 定义路由
Route::get('/users/{user}', function (User $user) {
    return $user;
});

// 底层实现（简化）
class SubstituteBindings
{
    public function handle($request, Closure $next)
    {
        $route = $request->route();
        
        // 解析路由参数
        foreach ($route->parameters() as $key => $value) {
            if ($this->isModelBinding($route, $key)) {
                $model = $this->resolveModel($route, $key, $value);
                $route->setParameter($key, $model);
            }
        }
        
        return $next($request);
    }
    
    protected function resolveModel($route, $key, $value)
    {
        $class = $route->getBindingCallback($key) 
            ?? $this->getModelClass($route, $key);
        
        return $class::findOrFail($value);
    }
}
```

#### 显式绑定

```php
// 在 RouteServiceProvider::boot() 中定义
public function boot()
{
    // 简单绑定
    Route::model('user', User::class);
    
    // 自定义绑定逻辑
    Route::bind('user', function ($value) {
        return User::where('name', $value)->firstOrFail();
    });
    
    // 范围绑定（Scoped Bindings）
    Route::get('/users/{user}/posts/{post:slug}', function (User $user, Post $post) {
        return $post; // 自动添加 where('user_id', $user->id)
    })->scopeBindings();
}
```

#### 软删除模型绑定

```php
// 默认忽略软删除的模型
Route::get('/users/{user}', function (User $user) {
    return $user; // 不会返回软删除的用户
});

// 包含软删除的模型
Route::get('/users/{user}', function (User $user) {
    return $user;
})->withTrashed();
```

### 5.4 路由缓存优化

#### 缓存原理

```php
// 生成缓存
php artisan route:cache

// RouteServiceProvider::boot() 加载缓存
public function boot()
{
    $this->routes(function () {
        // 如果存在缓存，直接加载
        if ($this->app->routesAreCached()) {
            require $this->app->getCachedRoutesPath();
            return;
        }
        
        // 否则加载路由文件
        Route::middleware('api')
            ->prefix('api')
            ->group(base_path('routes/api.php'));
        
        Route::middleware('web')
            ->group(base_path('routes/web.php'));
    });
}
```

#### 缓存文件结构

```php
// bootstrap/cache/routes-v7.php

<?php

/*
|--------------------------------------------------------------------------
| Load The Cached Routes
|--------------------------------------------------------------------------
*/

$app->booted(function () use ($app) {
    $app->make(\Illuminate\Contracts\Routing\Registrar::class)->group([
        'namespace' => 'App\\Http\\Controllers',
    ], function ($router) {
        // 所有路由的序列化数据
        $routes = [
            [
                'method' => 'GET',
                'uri' => 'users',
                'action' => [
                    'uses' => 'UserController@index',
                    'controller' => 'UserController@index',
                    'as' => 'users.index',
                ],
            ],
            // ... 更多路由
        ];
        
        foreach ($routes as $route) {
            $router->get($route['uri'], $route['action']);
        }
    });
});
```

### 5.5 路由系统面试题

**Q1: Laravel 路由是如何匹配的？性能如何优化？**

**A1**:

**匹配流程**：
1. 按 HTTP 方法过滤候选路由
2. 按注册顺序遍历路由
3. 对每个路由执行 4 个验证器：
   - UriValidator：URI 模式匹配
   - MethodValidator：HTTP 方法匹配
   - SchemeValidator：协议匹配（http/https）
   - HostValidator：域名匹配
4. 返回第一个匹配的路由

**性能优化**：

```php
// 1. 路由缓存（最重要）
php artisan route:cache
// 效果：跳过路由文件解析，直接加载序列化路由
// 提升：20-50% 启动速度

// 2. 路由排序（重要路由放前面）
// ❌ 不推荐
Route::get('/users/{id}/posts/{post}', ...);  // 复杂路由
Route::get('/users/active', ...);            // 简单路由

// ✅ 推荐
Route::get('/users/active', ...);            // 简单路由在前
Route::get('/users/{id}/posts/{post}', ...);  // 复杂路由在后

// 3. 使用路由组减少重复
Route::prefix('api/v1')
    ->middleware('api')
    ->group(base_path('routes/api.php'));

// 4. 避免过多动态路由
// ❌ 不推荐
Route::get('/page/{slug}', ...);  // 匹配所有路径

// ✅ 推荐
Route::get('/posts/{slug}', ...);  // 明确路径前缀
Route::get('/pages/{slug}', ...);

// 5. 使用路由名称而非 URL
route('users.show', $id);  // ✅ 推荐
url("/users/$id");         // ❌ 不推荐
```

**Q2: 路由模型绑定的原理是什么？如何自定义？**

**A2**:

**原理**：
通过 `SubstituteBindings` 中间件实现：

```php
// 1. 分析路由参数和控制器类型提示
Route::get('/users/{user}', function (User $user) {});

// 2. 检测到 $user 参数类型为 User 模型

// 3. 执行查询
$user = User::findOrFail($routeParameter);

// 4. 注入到控制器方法
```

**自定义方式**：

```php
// 方式1：自定义解析键
Route::get('/posts/{post:slug}', function (Post $post) {
    return $post;  // 使用 slug 而非 id
});

// 等价于
$post = Post::where('slug', $routeParameter)->firstOrFail();

// 方式2：在模型中定义默认键
class Post extends Model
{
    public function getRouteKeyName()
    {
        return 'slug';  // 全局使用 slug
    }
}

// 方式3：显式绑定
// RouteServiceProvider::boot()
Route::bind('user', function ($value) {
    // 自定义查询逻辑
    return User::where('name', $value)
        ->orWhere('email', $value)
        ->firstOrFail();
});

// 方式4：范围绑定（子资源）
Route::get('/users/{user}/posts/{post}', function (User $user, Post $post) {
    // 自动添加 where('user_id', $user->id)
    return $post;
})->scopeBindings();

// 方式5：自定义绑定回调
public function resolveRouteBinding($value, $field = null)
{
    return $this->where($field ?? 'id', $value)
        ->where('published', true)
        ->firstOrFail();
}
```

**Q3: 解释资源路由和 API 资源路由的区别？**

**A3**:

| 特性 | resource | apiResource |
|-----|----------|-------------|
| **生成路由数量** | 7个 | 5个 |
| **包含 create** | ✅ 是 | ❌ 否 |
| **包含 edit** | ✅ 是 | ❌ 否 |
| **用途** | Web 应用（需要表单页面） | API 接口（不需要表单） |

```php
// resource 路由
Route::resource('photos', PhotoController::class);
/*
GET    /photos              index
GET    /photos/create       create    ← Web 表单
POST   /photos              store
GET    /photos/{photo}      show
GET    /photos/{photo}/edit edit      ← Web 表单
PUT    /photos/{photo}      update
DELETE /photos/{photo}      destroy
*/

// apiResource 路由
Route::apiResource('photos', PhotoController::class);
/*
GET    /photos              index
POST   /photos              store
GET    /photos/{photo}      show
PUT    /photos/{photo}      update
DELETE /photos/{photo}      destroy
*/

// 实际使用建议
// API 路由文件
Route::prefix('v1')->group(function () {
    Route::apiResource('users', UserController::class);
    Route::apiResource('posts', PostController::class);
});

// Web 路由文件
Route::resource('photos', PhotoController::class);
```

**Q4: 路由组的属性有哪些？如何嵌套使用？**

**A4**:

**可用属性**：

```php
Route::group([
    // 1. middleware - 中间件
    'middleware' => ['auth', 'verified'],
    
    // 2. prefix - URL 前缀
    'prefix' => 'admin',
    
    // 3. name - 路由名称前缀
    'name' => 'admin.',
    
    // 4. namespace - 控制器命名空间
    'namespace' => 'Admin',
    
    // 5. domain - 子域名
    'domain' => 'admin.example.com',
    
    // 6. as - 路由名称前缀（name 的别名）
    'as' => 'admin.',
    
], function () {
    Route::get('/dashboard', [DashboardController::class, 'index'])
        ->name('dashboard'); // 完整名称: admin.dashboard
});
```

**嵌套使用**：

```php
// 嵌套路由组
Route::prefix('admin')
    ->middleware('auth')
    ->name('admin.')
    ->group(function () {
        // admin/users/*
        Route::prefix('users')
            ->name('users.')
            ->group(function () {
                Route::get('/', [UserController::class, 'index'])
                    ->name('index'); // admin.users.index
                
                Route::get('/{user}', [UserController::class, 'show'])
                    ->name('show'); // admin.users.show
            });
        
        // admin/posts/*
        Route::prefix('posts')
            ->name('posts.')
            ->group(function () {
                Route::get('/', [PostController::class, 'index'])
                    ->name('index'); // admin.posts.index
            });
    });

// 更优雅的写法
Route::name('admin.')
    ->prefix('admin')
    ->middleware(['auth', 'admin'])
    ->group(function () {
        Route::resource('users', UserController::class);
        Route::resource('posts', PostController::class);
    });
```

**Q5: 如何实现 API 版本控制？**

**A5**:

**方式1：URL 路径版本控制**

```php
// routes/api.php
Route::prefix('v1')
    ->namespace('Api\V1')
    ->group(base_path('routes/api_v1.php'));

Route::prefix('v2')
    ->namespace('Api\V2')
    ->group(base_path('routes/api_v2.php'));

// routes/api_v1.php
Route::get('/users', [UserController::class, 'index']);

// routes/api_v2.php
Route::get('/users', [UserController::class, 'index']); // 不同实现
```

**方式2：请求头版本控制**

```php
// 自定义中间件
class ApiVersion
{
    public function handle($request, Closure $next, $version)
    {
        $acceptHeader = $request->header('Accept');
        
        if (!str_contains($acceptHeader, "version=$version")) {
            return response()->json([
                'error' => 'Invalid API version'
            ], 400);
        }
        
        return $next($request);
    }
}

// 路由
Route::middleware(['api.version:v1'])
    ->prefix('api')
    ->group(base_path('routes/api_v1.php'));
```

**方式3：子域名版本控制**

```php
Route::domain('v1.api.example.com')
    ->group(base_path('routes/api_v1.php'));

Route::domain('v2.api.example.com')
    ->group(base_path('routes/api_v2.php'));
```

**方式4：Accept 头版本控制（推荐）**

```php
// 客户端请求
Accept: application/vnd.company.v1+json

// 中间件解析
class ApiVersionFromAccept
{
    public function handle($request, Closure $next)
    {
        $accept = $request->header('Accept');
        preg_match('/vnd\.company\.v(\d+)\+json/', $accept, $matches);
        
        $version = $matches[1] ?? '1';
        $request->attributes->set('api_version', $version);
        
        return $next($request);
    }
}

// 根据版本路由
Route::group(['middleware' => 'api.version'], function () {
    Route::get('/users', function (Request $request) {
        $version = $request->attributes->get('api_version');
        $controller = "Api\\V{$version}\\UserController";
        return app($controller)->index();
    });
});
```

---

## 结语

这份文档是 Laravel 框架核心知识的第一部分，涵盖了：
- Laravel 核心架构
- 服务容器与依赖注入
- 中间件机制
- 请求生命周期
- 路由系统

后续部分将继续深入讲解：
- Eloquent ORM
- 队列系统
- 缓存系统
- 事件系统
- 门面模式
- 高级面试题

请继续关注后续内容更新！


