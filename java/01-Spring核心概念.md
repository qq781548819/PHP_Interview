# Spring 核心概念

> 本文档详细讲解 Spring 框架的核心概念，包括 IoC、DI、AOP、Bean 生命周期等。

---

## 一、IoC（控制反转）

### 1.1 什么是 IoC

**控制反转（Inversion of Control）**：将对象的创建和依赖关系的管理从应用代码中剥离，交给容器（Spring）来管理。

**传统方式（硬编码）**：
```java
public class UserService {
    // 应用代码直接创建依赖对象
    private UserDao userDao = new UserDaoImpl();
    
    public void addUser(User user) {
        userDao.save(user);
    }
}
```

**Spring IoC 方式**：
```java
@Service
public class UserService {
    // 由 Spring 容器注入依赖对象
    @Autowired
    private UserDao userDao;
    
    public void addUser(User user) {
        userDao.save(user);
    }
}
```

### 1.2 IoC 容器

Spring 提供两种 IoC 容器：

1. **BeanFactory**：基础容器，懒加载
2. **ApplicationContext**：企业级容器，预加载（常用）

```java
// 加载配置文件创建容器
ApplicationContext context = new ClassPathXmlApplicationContext("applicationContext.xml");

// 从容器获取 Bean
UserService userService = context.getBean("userService", UserService.class);
```

---

## 二、DI（依赖注入）

### 2.1 什么是 DI

**依赖注入（Dependency Injection）**：IoC 的具体实现方式，容器将依赖的对象注入到目标对象中。

### 2.2 注入方式

#### 1. 构造器注入（推荐）
```java
@Service
public class UserService {
    
    private final UserDao userDao;
    private final EmailService emailService;
    
    // 构造器注入：依赖不可变，线程安全
    public UserService(UserDao userDao, EmailService emailService) {
        this.userDao = userDao;
        this.emailService = emailService;
    }
}
```

**优点**：
- 依赖明确，不可变
- 保证依赖不为 null
- 便于单元测试

#### 2. Setter 注入
```java
@Service
public class UserService {
    
    private UserDao userDao;
    
    @Autowired
    public void setUserDao(UserDao userDao) {
        this.userDao = userDao;
    }
}
```

#### 3. 字段注入（不推荐）
```java
@Service
public class UserService {
    
    @Autowired
    private UserDao userDao; // 依赖不明确，难以测试
}
```

### 2.3 注入注解

```java
@Service
public class UserService {
    
    // 1. @Autowired（Spring 注解）
    @Autowired
    private UserDao userDao;
    
    // 2. @Resource（Java 标准注解）
    @Resource
    private EmailService emailService;
    
    // 3. @Inject（Java 标准注解）
    @Inject
    private SmsService smsService;
}
```

**区别**：
- `@Autowired`：按类型注入，可配合 `@Qualifier` 按名称注入
- `@Resource`：按名称注入，找不到再按类型
- `@Inject`：类似 `@Autowired`，需要引入 javax.inject 依赖

---

## 三、AOP（面向切面编程）

### 3.1 什么是 AOP

**AOP（Aspect Oriented Programming）**：将横切关注点（日志、事务、权限等）从业务逻辑中分离出来，实现代码的解耦。

### 3.2 核心概念

- **切面（Aspect）**：横切关注点的模块化
- **连接点（JoinPoint）**：程序执行的某个特定位置（方法调用、异常抛出等）
- **切点（Pointcut）**：连接点的集合，定义哪些方法需要被拦截
- **通知（Advice）**：切面在特定连接点执行的动作
- **织入（Weaving）**：将切面代码应用到目标对象的过程

### 3.3 通知类型

```java
@Aspect
@Component
@Slf4j
public class LogAspect {
    
    /**
     * 前置通知：方法执行前
     */
    @Before("execution(* com.example.service.*.*(..))")
    public void before(JoinPoint joinPoint) {
        String methodName = joinPoint.getSignature().getName();
        Object[] args = joinPoint.getArgs();
        log.info("方法执行前: method={}, args={}", methodName, args);
    }
    
    /**
     * 后置通知：方法执行后（无论是否异常）
     */
    @After("execution(* com.example.service.*.*(..))")
    public void after(JoinPoint joinPoint) {
        log.info("方法执行后: method={}", joinPoint.getSignature().getName());
    }
    
    /**
     * 返回通知：方法成功返回后
     */
    @AfterReturning(
        pointcut = "execution(* com.example.service.*.*(..))",
        returning = "result"
    )
    public void afterReturning(JoinPoint joinPoint, Object result) {
        log.info("方法返回: method={}, result={}", 
            joinPoint.getSignature().getName(), result);
    }
    
    /**
     * 异常通知：方法抛出异常后
     */
    @AfterThrowing(
        pointcut = "execution(* com.example.service.*.*(..))",
        throwing = "ex"
    )
    public void afterThrowing(JoinPoint joinPoint, Exception ex) {
        log.error("方法异常: method={}, exception={}", 
            joinPoint.getSignature().getName(), ex.getMessage());
    }
    
    /**
     * 环绕通知：完全控制方法执行
     */
    @Around("execution(* com.example.service.*.*(..))")
    public Object around(ProceedingJoinPoint pjp) throws Throwable {
        long startTime = System.currentTimeMillis();
        
        try {
            // 执行目标方法
            Object result = pjp.proceed();
            
            long endTime = System.currentTimeMillis();
            log.info("方法执行耗时: method={}, time={}ms", 
                pjp.getSignature().getName(), endTime - startTime);
            
            return result;
        } catch (Exception e) {
            log.error("方法执行异常: method={}", pjp.getSignature().getName(), e);
            throw e;
        }
    }
}
```

### 3.4 切点表达式

```java
@Aspect
@Component
public class PointcutExamples {
    
    // 1. execution：方法执行
    // 格式：execution(修饰符? 返回值类型 包路径.类名.方法名(参数) throws 异常?)
    @Pointcut("execution(public * com.example.service.*.*(..))")
    public void publicMethods() {}
    
    // 2. within：指定类型内的方法
    @Pointcut("within(com.example.service..*)")
    public void inServicePackage() {}
    
    // 3. @annotation：带有指定注解的方法
    @Pointcut("@annotation(com.example.annotation.Log)")
    public void logAnnotatedMethods() {}
    
    // 4. @within：带有指定注解的类中的方法
    @Pointcut("@within(org.springframework.stereotype.Service)")
    public void serviceClasses() {}
    
    // 5. args：参数匹配
    @Pointcut("execution(* com.example.service.*.*(Long, ..))") // 第一个参数是 Long 类型
    public void methodsWithLongParam() {}
    
    // 6. 组合切点
    @Pointcut("publicMethods() && inServicePackage()")
    public void combinedPointcut() {}
}
```

### 3.5 实战案例：操作日志

**自定义注解**
```java
@Target(ElementType.METHOD)
@Retention(RetentionPolicy.RUNTIME)
@Documented
public @interface OperationLog {
    /**
     * 操作模块
     */
    String module() default "";
    
    /**
     * 操作类型
     */
    String type() default "";
    
    /**
     * 操作说明
     */
    String description() default "";
}
```

**切面实现**
```java
@Aspect
@Component
@Slf4j
public class OperationLogAspect {
    
    @Autowired
    private OperationLogService operationLogService;
    
    @Around("@annotation(operationLog)")
    public Object around(ProceedingJoinPoint pjp, OperationLog operationLog) throws Throwable {
        long startTime = System.currentTimeMillis();
        
        // 获取请求信息
        HttpServletRequest request = 
            ((ServletRequestAttributes) RequestContextHolder.getRequestAttributes()).getRequest();
        
        // 构建日志对象
        OperationLogDO logDO = new OperationLogDO();
        logDO.setModule(operationLog.module());
        logDO.setType(operationLog.type());
        logDO.setDescription(operationLog.description());
        logDO.setMethod(pjp.getSignature().getName());
        logDO.setRequestUri(request.getRequestURI());
        logDO.setRequestMethod(request.getMethod());
        logDO.setRequestParams(JSON.toJSONString(pjp.getArgs()));
        logDO.setIp(getIpAddress(request));
        logDO.setUserAgent(request.getHeader("User-Agent"));
        logDO.setStartTime(new Date(startTime));
        
        // 获取当前用户
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        if (authentication != null) {
            logDO.setUsername(authentication.getName());
        }
        
        try {
            // 执行目标方法
            Object result = pjp.proceed();
            
            long endTime = System.currentTimeMillis();
            logDO.setStatus(1); // 成功
            logDO.setCostTime(endTime - startTime);
            
            return result;
        } catch (Exception e) {
            logDO.setStatus(0); // 失败
            logDO.setErrorMsg(e.getMessage());
            throw e;
        } finally {
            // 异步保存日志
            operationLogService.saveLogAsync(logDO);
        }
    }
}
```

**使用示例**
```java
@RestController
@RequestMapping("/api/user")
public class UserController {
    
    @PostMapping
    @OperationLog(module = "用户管理", type = "新增", description = "创建用户")
    public Result<Void> create(@Valid @RequestBody UserCreateDTO dto) {
        userService.createUser(dto);
        return Result.success();
    }
    
    @PutMapping("/{id}")
    @OperationLog(module = "用户管理", type = "修改", description = "更新用户信息")
    public Result<Void> update(@PathVariable Long id, @Valid @RequestBody UserUpdateDTO dto) {
        userService.updateUser(id, dto);
        return Result.success();
    }
}
```

---

## 四、Bean 生命周期

### 4.1 完整生命周期

```java
/**
 * Bean 生命周期示例
 */
@Component
public class LifecycleBean implements BeanNameAware, BeanFactoryAware, 
        ApplicationContextAware, InitializingBean, DisposableBean {
    
    private String name;
    
    public LifecycleBean() {
        System.out.println("1. 构造器：创建 Bean 实例");
    }
    
    public void setName(String name) {
        this.name = name;
        System.out.println("2. 属性注入：设置属性值");
    }
    
    @Override
    public void setBeanName(String name) {
        System.out.println("3. BeanNameAware：设置 Bean 名称");
    }
    
    @Override
    public void setBeanFactory(BeanFactory beanFactory) {
        System.out.println("4. BeanFactoryAware：设置 BeanFactory");
    }
    
    @Override
    public void setApplicationContext(ApplicationContext applicationContext) {
        System.out.println("5. ApplicationContextAware：设置 ApplicationContext");
    }
    
    @PostConstruct
    public void postConstruct() {
        System.out.println("6. @PostConstruct：初始化前处理");
    }
    
    @Override
    public void afterPropertiesSet() {
        System.out.println("7. InitializingBean：属性设置后初始化");
    }
    
    public void initMethod() {
        System.out.println("8. init-method：自定义初始化方法");
    }
    
    @PreDestroy
    public void preDestroy() {
        System.out.println("9. @PreDestroy：销毁前处理");
    }
    
    @Override
    public void destroy() {
        System.out.println("10. DisposableBean：销毁 Bean");
    }
    
    public void destroyMethod() {
        System.out.println("11. destroy-method：自定义销毁方法");
    }
}
```

**配置类**
```java
@Configuration
public class BeanConfig {
    
    @Bean(initMethod = "initMethod", destroyMethod = "destroyMethod")
    public LifecycleBean lifecycleBean() {
        LifecycleBean bean = new LifecycleBean();
        bean.setName("示例Bean");
        return bean;
    }
}
```

### 4.2 Bean 作用域

```java
@Configuration
public class ScopeConfig {
    
    /**
     * singleton：单例（默认）
     * 容器启动时创建，整个生命周期只有一个实例
     */
    @Bean
    @Scope("singleton")
    public UserService singletonBean() {
        return new UserService();
    }
    
    /**
     * prototype：原型
     * 每次获取时创建新实例
     */
    @Bean
    @Scope("prototype")
    public UserService prototypeBean() {
        return new UserService();
    }
    
    /**
     * request：请求
     * 每个 HTTP 请求创建一个实例（Web 应用）
     */
    @Bean
    @Scope(value = WebApplicationContext.SCOPE_REQUEST, proxyMode = ScopedProxyMode.TARGET_CLASS)
    public UserService requestBean() {
        return new UserService();
    }
    
    /**
     * session：会话
     * 每个 HTTP Session 创建一个实例（Web 应用）
     */
    @Bean
    @Scope(value = WebApplicationContext.SCOPE_SESSION, proxyMode = ScopedProxyMode.TARGET_CLASS)
    public UserService sessionBean() {
        return new UserService();
    }
}
```

---

## 五、配置方式

### 5.1 XML 配置（传统）

```xml
<?xml version="1.0" encoding="UTF-8"?>
<beans xmlns="http://www.springframework.org/schema/beans"
       xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
       xsi:schemaLocation="http://www.springframework.org/schema/beans
       http://www.springframework.org/schema/beans/spring-beans.xsd">
    
    <!-- Bean 定义 -->
    <bean id="userDao" class="com.example.dao.UserDaoImpl" />
    
    <bean id="userService" class="com.example.service.UserServiceImpl">
        <!-- 构造器注入 -->
        <constructor-arg ref="userDao" />
        
        <!-- 属性注入 -->
        <property name="maxRetryTimes" value="3" />
    </bean>
    
    <!-- 自动扫描 -->
    <context:component-scan base-package="com.example" />
</beans>
```

### 5.2 注解配置（常用）

```java
/**
 * 组件扫描注解
 */
@Component      // 通用组件
@Service        // 业务逻辑层
@Repository     // 数据访问层
@Controller     // 控制层
@RestController // RESTful 控制层
@Configuration  // 配置类

/**
 * 依赖注入注解
 */
@Autowired      // 自动装配
@Qualifier      // 指定 Bean 名称
@Resource       // Java 标准注解
@Value          // 注入配置值

/**
 * 配置注解
 */
@ComponentScan  // 组件扫描
@PropertySource // 加载配置文件
@Import         // 导入其他配置类
@Conditional    // 条件装配
```

### 5.3 Java 配置（推荐）

```java
@Configuration
@ComponentScan(basePackages = "com.example")
@PropertySource("classpath:application.properties")
public class AppConfig {
    
    @Value("${database.url}")
    private String databaseUrl;
    
    /**
     * 定义 Bean
     */
    @Bean
    public DataSource dataSource() {
        DruidDataSource dataSource = new DruidDataSource();
        dataSource.setUrl(databaseUrl);
        dataSource.setUsername("root");
        dataSource.setPassword("password");
        return dataSource;
    }
    
    /**
     * Bean 依赖
     */
    @Bean
    public UserDao userDao(DataSource dataSource) {
        return new UserDaoImpl(dataSource);
    }
    
    /**
     * 条件装配
     */
    @Bean
    @ConditionalOnProperty(name = "cache.enabled", havingValue = "true")
    public CacheManager cacheManager() {
        return new RedisCacheManager();
    }
}
```

---

## 六、Spring 核心源码解析

### 6.1 IoC 容器启动流程

```java
public class SpringIoCProcess {
    
    public static void main(String[] args) {
        // 1. 创建容器
        AnnotationConfigApplicationContext context = 
            new AnnotationConfigApplicationContext();
        
        /**
         * 容器启动流程：
         * 
         * 1. prepareRefresh()
         *    - 设置启动时间
         *    - 设置活跃状态
         *    - 初始化属性源
         * 
         * 2. obtainFreshBeanFactory()
         *    - 创建 BeanFactory
         *    - 加载 BeanDefinition
         * 
         * 3. prepareBeanFactory()
         *    - 设置 BeanFactory 的类加载器
         *    - 添加后置处理器
         * 
         * 4. postProcessBeanFactory()
         *    - BeanFactory 准备工作完成后的后置处理
         * 
         * 5. invokeBeanFactoryPostProcessors()
         *    - 执行 BeanFactoryPostProcessor
         *    - 扫描并注册 BeanDefinition
         * 
         * 6. registerBeanPostProcessors()
         *    - 注册 BeanPostProcessor
         * 
         * 7. initMessageSource()
         *    - 初始化国际化资源
         * 
         * 8. initApplicationEventMulticaster()
         *    - 初始化事件广播器
         * 
         * 9. onRefresh()
         *    - 子类扩展点
         * 
         * 10. registerListeners()
         *     - 注册事件监听器
         * 
         * 11. finishBeanFactoryInitialization()
         *     - 实例化所有单例 Bean
         * 
         * 12. finishRefresh()
         *     - 完成刷新，发布事件
         */
        
        context.register(AppConfig.class);
        context.refresh();
        
        // 2. 获取 Bean
        UserService userService = context.getBean(UserService.class);
        
        // 3. 关闭容器
        context.close();
    }
}
```

### 6.2 Bean 创建流程

```java
/**
 * Bean 创建流程（AbstractAutowireCapableBeanFactory.doCreateBean）
 */
protected Object doCreateBean(String beanName, RootBeanDefinition mbd, Object[] args) {
    // 1. 创建 Bean 实例
    BeanWrapper instanceWrapper = createBeanInstance(beanName, mbd, args);
    Object bean = instanceWrapper.getWrappedInstance();
    
    // 2. 属性赋值
    populateBean(beanName, mbd, instanceWrapper);
    
    // 3. 初始化 Bean
    Object exposedObject = initializeBean(beanName, bean, mbd);
    
    return exposedObject;
}

/**
 * 初始化 Bean
 */
protected Object initializeBean(String beanName, Object bean, RootBeanDefinition mbd) {
    // 1. 执行 Aware 接口方法
    invokeAwareMethods(beanName, bean);
    
    // 2. 执行 BeanPostProcessor 前置处理
    Object wrappedBean = applyBeanPostProcessorsBeforeInitialization(bean, beanName);
    
    // 3. 执行初始化方法
    invokeInitMethods(beanName, wrappedBean, mbd);
    
    // 4. 执行 BeanPostProcessor 后置处理
    wrappedBean = applyBeanPostProcessorsAfterInitialization(wrappedBean, beanName);
    
    return wrappedBean;
}
```

---

## 七、面试高频题

### Q1：Spring IoC 的理解？

**答**：
IoC（控制反转）是 Spring 的核心思想，将对象的创建和依赖关系的管理从应用代码中剥离，交给 Spring 容器来管理。

**好处**：
1. 降低耦合度
2. 提高代码的可测试性
3. 便于维护和扩展

**实现方式**：依赖注入（DI），包括构造器注入、Setter 注入、字段注入

### Q2：Spring AOP 的应用场景？

**答**：
1. **日志记录**：记录方法调用日志
2. **性能监控**：统计方法执行时间
3. **事务管理**：声明式事务
4. **权限控制**：方法级权限验证
5. **异常处理**：统一异常处理

### Q3：Bean 的作用域有哪些？

**答**：
1. **singleton**：单例（默认），整个容器只有一个实例
2. **prototype**：原型，每次获取创建新实例
3. **request**：每个 HTTP 请求一个实例（Web 应用）
4. **session**：每个 HTTP Session 一个实例（Web 应用）
5. **application**：每个 ServletContext 一个实例（Web 应用）

### Q4：Spring 如何解决循环依赖？

**答**：
Spring 通过**三级缓存**解决单例 Bean 的循环依赖：

1. **一级缓存（singletonObjects）**：存放完全初始化好的 Bean
2. **二级缓存（earlySingletonObjects）**：存放早期暴露的 Bean（已实例化但未初始化完成）
3. **三级缓存（singletonFactories）**：存放 Bean 工厂对象

**流程**：
1. A 创建时，将 A 的工厂对象放入三级缓存
2. A 依赖 B，开始创建 B
3. B 依赖 A，从三级缓存获取 A 的工厂对象，创建早期 A，放入二级缓存
4. B 创建完成，放入一级缓存
5. A 注入 B，完成初始化，放入一级缓存

**注意**：只能解决单例 Bean 的循环依赖，原型 Bean 无法解决

---

## 总结

Spring 核心概念是面试和开发的基础，需要深入理解：

1. **IoC/DI**：理解原理和实现方式
2. **AOP**：掌握切点表达式和实战应用
3. **Bean 生命周期**：理解完整流程和扩展点
4. **配置方式**：熟练使用注解配置和 Java 配置
5. **源码理解**：了解容器启动和 Bean 创建流程

**下一步学习**：
- Spring Boot 自动配置原理
- Spring MVC 请求处理流程
- Spring 事务管理原理

