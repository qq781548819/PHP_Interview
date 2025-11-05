# Spring Boot 详解

> 本文档详细讲解 Spring Boot 的核心特性、自动配置原理、常用组件和最佳实践。

---

## 一、Spring Boot 简介

### 1.1 什么是 Spring Boot

Spring Boot 是基于 Spring 框架的快速开发脚手架，旨在简化 Spring 应用的初始搭建和开发过程。

**核心特性**：
1. **自动配置**：根据依赖自动配置 Spring 应用
2. **起步依赖**：简化 Maven/Gradle 配置
3. **内嵌服务器**：无需部署 WAR 包
4. **生产就绪**：提供监控、健康检查等功能
5. **无代码生成**：无需 XML 配置

### 1.2 Spring Boot vs Spring

| 对比项 | Spring | Spring Boot |
|-------|--------|-------------|
| **配置** | 需要大量 XML 或 Java 配置 | 自动配置，约定优于配置 |
| **依赖管理** | 需要手动管理版本 | 起步依赖自动管理 |
| **服务器** | 需要外部 Tomcat 等 | 内嵌 Tomcat/Jetty/Undertow |
| **部署** | WAR 包 | JAR 包（可执行） |
| **开发效率** | 较低 | 高 |

---

## 二、快速开始

### 2.1 创建项目

**方式1：Spring Initializr（推荐）**
```
访问：https://start.spring.io/
选择：
- Project: Maven
- Language: Java
- Spring Boot: 2.7.x
- Dependencies: Spring Web, Spring Data JPA, MySQL Driver
```

**方式2：IDEA 创建**
```
File → New → Project → Spring Initializr
```

### 2.2 项目结构

```
my-spring-boot-app/
├── src/
│   ├── main/
│   │   ├── java/
│   │   │   └── com/example/demo/
│   │   │       ├── DemoApplication.java     # 启动类
│   │   │       ├── controller/              # 控制器
│   │   │       ├── service/                 # 服务层
│   │   │       ├── repository/              # 数据访问层
│   │   │       ├── model/                   # 实体类
│   │   │       ├── config/                  # 配置类
│   │   │       └── exception/               # 异常处理
│   │   └── resources/
│   │       ├── application.yml              # 配置文件
│   │       ├── application-dev.yml          # 开发环境
│   │       ├── application-prod.yml         # 生产环境
│   │       ├── static/                      # 静态资源
│   │       └── templates/                   # 模板文件
│   └── test/                                # 测试
├── target/                                  # 编译输出
├── pom.xml                                  # Maven配置
└── README.md
```

### 2.3 启动类

```java
@SpringBootApplication
public class DemoApplication {
    
    public static void main(String[] args) {
        SpringApplication.run(DemoApplication.class, args);
    }
}
```

**@SpringBootApplication 等价于**：
```java
@SpringBootConfiguration  // 等同于 @Configuration
@EnableAutoConfiguration  // 开启自动配置
@ComponentScan           // 组件扫描
```

---

## 三、自动配置原理

### 3.1 @EnableAutoConfiguration

```java
@Target(ElementType.TYPE)
@Retention(RetentionPolicy.RUNTIME)
@Documented
@Inherited
@AutoConfigurationPackage
@Import(AutoConfigurationImportSelector.class)  // 关键
public @interface EnableAutoConfiguration {
}
```

### 3.2 AutoConfigurationImportSelector

**核心方法**：
```java
public class AutoConfigurationImportSelector implements DeferredImportSelector {
    
    @Override
    public String[] selectImports(AnnotationMetadata annotationMetadata) {
        // 1. 检查自动配置是否开启
        if (!isEnabled(annotationMetadata)) {
            return NO_IMPORTS;
        }
        
        // 2. 加载自动配置类
        AutoConfigurationEntry autoConfigurationEntry = 
            getAutoConfigurationEntry(annotationMetadata);
        
        return StringUtils.toStringArray(autoConfigurationEntry.getConfigurations());
    }
    
    protected AutoConfigurationEntry getAutoConfigurationEntry(AnnotationMetadata annotationMetadata) {
        // 3. 从 META-INF/spring.factories 加载配置类
        List<String> configurations = getCandidateConfigurations(annotationMetadata, attributes);
        
        // 4. 去重
        configurations = removeDuplicates(configurations);
        
        // 5. 排除不需要的配置
        Set<String> exclusions = getExclusions(annotationMetadata, attributes);
        configurations.removeAll(exclusions);
        
        // 6. 过滤（根据@Conditional注解）
        configurations = getConfigurationClassFilter().filter(configurations);
        
        return new AutoConfigurationEntry(configurations, exclusions);
    }
}
```

### 3.3 spring.factories

**位置**：`META-INF/spring.factories`

```properties
# Auto Configure
org.springframework.boot.autoconfigure.EnableAutoConfiguration=\
org.springframework.boot.autoconfigure.admin.SpringApplicationAdminJmxAutoConfiguration,\
org.springframework.boot.autoconfigure.aop.AopAutoConfiguration,\
org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration,\
org.springframework.boot.autoconfigure.web.servlet.WebMvcAutoConfiguration
```

### 3.4 条件注解

```java
@Configuration
@ConditionalOnClass(DataSource.class)  // 类存在时生效
@ConditionalOnMissingBean(DataSource.class)  // Bean不存在时生效
@EnableConfigurationProperties(DataSourceProperties.class)
public class DataSourceAutoConfiguration {
    
    @Bean
    @ConditionalOnProperty(name = "spring.datasource.type", havingValue = "hikari")
    public DataSource hikariDataSource() {
        return DataSourceBuilder.create()
            .type(HikariDataSource.class)
            .build();
    }
}
```

**常用条件注解**：
- `@ConditionalOnClass`：类存在
- `@ConditionalOnMissingClass`：类不存在
- `@ConditionalOnBean`：Bean存在
- `@ConditionalOnMissingBean`：Bean不存在
- `@ConditionalOnProperty`：属性匹配
- `@ConditionalOnResource`：资源存在
- `@ConditionalOnWebApplication`：Web应用
- `@ConditionalOnExpression`：SpEL表达式

---

## 四、配置文件

### 4.1 application.yml

```yaml
# 服务器配置
server:
  port: 8080
  servlet:
    context-path: /api
  
# 数据源配置
spring:
  datasource:
    driver-class-name: com.mysql.cj.jdbc.Driver
    url: jdbc:mysql://localhost:3306/demo?useUnicode=true&characterEncoding=utf8&serverTimezone=Asia/Shanghai
    username: root
    password: password
    hikari:
      maximum-pool-size: 20
      minimum-idle: 5
  
  # JPA配置
  jpa:
    show-sql: true
    hibernate:
      ddl-auto: update
    properties:
      hibernate:
        format_sql: true
  
  # Redis配置
  redis:
    host: localhost
    port: 6379
    password: 
    lettuce:
      pool:
        max-active: 8
        max-wait: -1ms
        max-idle: 8
        min-idle: 0
  
  # 日志配置
  logging:
    level:
      root: INFO
      com.example: DEBUG
    file:
      name: logs/app.log

# 自定义配置
app:
  name: Demo Application
  version: 1.0.0
```

### 4.2 多环境配置

**application.yml**（主配置）：
```yaml
spring:
  profiles:
    active: dev  # 激活dev环境
```

**application-dev.yml**（开发环境）：
```yaml
server:
  port: 8080

spring:
  datasource:
    url: jdbc:mysql://localhost:3306/demo_dev
```

**application-prod.yml**（生产环境）：
```yaml
server:
  port: 80

spring:
  datasource:
    url: jdbc:mysql://prod-server:3306/demo_prod
```

**启动时指定环境**：
```bash
# 方式1：配置文件
spring.profiles.active=prod

# 方式2：启动参数
java -jar app.jar --spring.profiles.active=prod

# 方式3：环境变量
export SPRING_PROFILES_ACTIVE=prod
```

### 4.3 @ConfigurationProperties

**配置类**：
```java
@Component
@ConfigurationProperties(prefix = "app")
@Data
public class AppProperties {
    private String name;
    private String version;
    private String author;
    
    private Database database = new Database();
    
    @Data
    public static class Database {
        private String url;
        private String username;
        private String password;
    }
}
```

**配置文件**：
```yaml
app:
  name: Demo App
  version: 1.0.0
  author: John
  database:
    url: jdbc:mysql://localhost:3306/demo
    username: root
    password: password
```

**使用**：
```java
@Service
public class UserService {
    
    @Autowired
    private AppProperties appProperties;
    
    public void printConfig() {
        System.out.println("App Name: " + appProperties.getName());
        System.out.println("Version: " + appProperties.getVersion());
    }
}
```

---

## 五、Web 开发

### 5.1 RESTful API

```java
@RestController
@RequestMapping("/api/user")
@Slf4j
public class UserController {
    
    @Autowired
    private UserService userService;
    
    /**
     * 查询用户列表
     */
    @GetMapping
    public Result<Page<UserVO>> list(
            @RequestParam(defaultValue = "1") Integer pageNum,
            @RequestParam(defaultValue = "20") Integer pageSize,
            @RequestParam(required = false) String keyword) {
        
        Page<UserVO> page = userService.queryUserList(pageNum, pageSize, keyword);
        return Result.success(page);
    }
    
    /**
     * 获取用户详情
     */
    @GetMapping("/{id}")
    public Result<UserVO> get(@PathVariable Long id) {
        UserVO user = userService.getUserById(id);
        return Result.success(user);
    }
    
    /**
     * 创建用户
     */
    @PostMapping
    public Result<Long> create(@Valid @RequestBody UserCreateDTO dto) {
        Long userId = userService.createUser(dto);
        return Result.success(userId);
    }
    
    /**
     * 更新用户
     */
    @PutMapping("/{id}")
    public Result<Void> update(
            @PathVariable Long id,
            @Valid @RequestBody UserUpdateDTO dto) {
        userService.updateUser(id, dto);
        return Result.success();
    }
    
    /**
     * 删除用户
     */
    @DeleteMapping("/{id}")
    public Result<Void> delete(@PathVariable Long id) {
        userService.deleteUser(id);
        return Result.success();
    }
}
```

### 5.2 统一响应格式

**Result 类**：
```java
@Data
@AllArgsConstructor
@NoArgsConstructor
public class Result<T> {
    private Integer code;
    private String message;
    private T data;
    
    public static <T> Result<T> success() {
        return new Result<>(200, "成功", null);
    }
    
    public static <T> Result<T> success(T data) {
        return new Result<>(200, "成功", data);
    }
    
    public static <T> Result<T> error(String message) {
        return new Result<>(500, message, null);
    }
    
    public static <T> Result<T> error(Integer code, String message) {
        return new Result<>(code, message, null);
    }
}
```

### 5.3 全局异常处理

```java
@RestControllerAdvice
@Slf4j
public class GlobalExceptionHandler {
    
    /**
     * 业务异常
     */
    @ExceptionHandler(BusinessException.class)
    public Result<Void> handleBusinessException(BusinessException e) {
        log.error("业务异常: {}", e.getMessage());
        return Result.error(e.getCode(), e.getMessage());
    }
    
    /**
     * 参数验证异常
     */
    @ExceptionHandler(MethodArgumentNotValidException.class)
    public Result<Void> handleValidException(MethodArgumentNotValidException e) {
        BindingResult result = e.getBindingResult();
        String message = result.getFieldError().getDefaultMessage();
        log.error("参数验证失败: {}", message);
        return Result.error(400, message);
    }
    
    /**
     * 系统异常
     */
    @ExceptionHandler(Exception.class)
    public Result<Void> handleException(Exception e) {
        log.error("系统异常", e);
        return Result.error("系统异常，请联系管理员");
    }
}
```

### 5.4 参数验证

**DTO**：
```java
@Data
public class UserCreateDTO {
    
    @NotBlank(message = "用户名不能为空")
    @Length(min = 3, max = 20, message = "用户名长度必须在3-20之间")
    private String username;
    
    @NotBlank(message = "密码不能为空")
    @Length(min = 6, message = "密码长度不能小于6")
    private String password;
    
    @NotBlank(message = "邮箱不能为空")
    @Email(message = "邮箱格式不正确")
    private String email;
    
    @NotNull(message = "年龄不能为空")
    @Min(value = 18, message = "年龄不能小于18")
    @Max(value = 100, message = "年龄不能大于100")
    private Integer age;
    
    @Pattern(regexp = "^1[3-9]\\d{9}$", message = "手机号格式不正确")
    private String mobile;
}
```

**Controller**：
```java
@PostMapping
public Result<Long> create(@Valid @RequestBody UserCreateDTO dto) {
    // @Valid 会自动触发参数验证
    Long userId = userService.createUser(dto);
    return Result.success(userId);
}
```

---

## 六、数据访问

### 6.1 Spring Data JPA

**Entity**：
```java
@Entity
@Table(name = "user")
@Data
public class User {
    
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    
    @Column(nullable = false, unique = true, length = 50)
    private String username;
    
    @Column(nullable = false, length = 100)
    private String password;
    
    @Column(length = 50)
    private String email;
    
    @Column(name = "create_time")
    @CreationTimestamp
    private Date createTime;
    
    @Column(name = "update_time")
    @UpdateTimestamp
    private Date updateTime;
}
```

**Repository**：
```java
@Repository
public interface UserRepository extends JpaRepository<User, Long> {
    
    // 方法名查询
    User findByUsername(String username);
    
    List<User> findByEmailContaining(String email);
    
    // @Query 查询
    @Query("SELECT u FROM User u WHERE u.username = :username AND u.status = 1")
    User findActiveUser(@Param("username") String username);
    
    // 原生SQL查询
    @Query(value = "SELECT * FROM user WHERE username = ?1", nativeQuery = true)
    User findByUsernameNative(String username);
}
```

### 6.2 MyBatis-Plus

**配置**：
```yaml
mybatis-plus:
  mapper-locations: classpath:mapper/*.xml
  type-aliases-package: com.example.model
  configuration:
    map-underscore-to-camel-case: true
    log-impl: org.apache.ibatis.logging.stdout.StdOutImpl
  global-config:
    db-config:
      id-type: auto
      logic-delete-field: deleted
      logic-delete-value: 1
      logic-not-delete-value: 0
```

**Entity**：
```java
@Data
@TableName("user")
public class User {
    
    @TableId(type = IdType.AUTO)
    private Long id;
    
    private String username;
    
    private String password;
    
    private String email;
    
    @TableField(fill = FieldFill.INSERT)
    private Date createTime;
    
    @TableField(fill = FieldFill.INSERT_UPDATE)
    private Date updateTime;
    
    @TableLogic
    private Integer deleted;
}
```

**Mapper**：
```java
@Mapper
public interface UserMapper extends BaseMapper<User> {
    
    // 继承BaseMapper后自动拥有CRUD方法
    // - selectById
    // - selectList
    // - insert
    // - updateById
    // - deleteById
    // 等
}
```

**Service**：
```java
@Service
public class UserService extends ServiceImpl<UserMapper, User> {
    
    public Page<User> queryUserPage(Integer pageNum, Integer pageSize, String keyword) {
        Page<User> page = new Page<>(pageNum, pageSize);
        
        LambdaQueryWrapper<User> wrapper = new LambdaQueryWrapper<>();
        wrapper.like(StringUtils.isNotBlank(keyword), User::getUsername, keyword)
               .or()
               .like(StringUtils.isNotBlank(keyword), User::getEmail, keyword)
               .orderByDesc(User::getCreateTime);
        
        return page(page, wrapper);
    }
}
```

---

## 七、监控与运维

### 7.1 Actuator

**引入依赖**：
```xml
<dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-actuator</artifactId>
</dependency>
```

**配置**：
```yaml
management:
  endpoints:
    web:
      exposure:
        include: '*'  # 暴露所有端点
  endpoint:
    health:
      show-details: always
```

**常用端点**：
- `/actuator/health`：健康检查
- `/actuator/info`：应用信息
- `/actuator/metrics`：度量指标
- `/actuator/env`：环境变量
- `/actuator/loggers`：日志配置
- `/actuator/threaddump`：线程信息
- `/actuator/heapdump`：堆内存快照

### 7.2 自定义健康检查

```java
@Component
public class CustomHealthIndicator implements HealthIndicator {
    
    @Autowired
    private RedisTemplate<String, Object> redisTemplate;
    
    @Override
    public Health health() {
        try {
            // 检查 Redis 连接
            redisTemplate.getConnectionFactory().getConnection().ping();
            return Health.up().withDetail("redis", "可用").build();
        } catch (Exception e) {
            return Health.down().withDetail("redis", "不可用").withException(e).build();
        }
    }
}
```

---

## 八、打包部署

### 8.1 打包

```bash
# Maven 打包
mvn clean package -DskipTests

# Gradle 打包
gradle build
```

### 8.2 运行

```bash
# 直接运行
java -jar app.jar

# 指定端口
java -jar app.jar --server.port=8081

# 指定环境
java -jar app.jar --spring.profiles.active=prod

# 后台运行
nohup java -jar app.jar > app.log 2>&1 &
```

### 8.3 Docker 部署

**Dockerfile**：
```dockerfile
FROM openjdk:8-jre-alpine

WORKDIR /app

COPY target/app.jar app.jar

EXPOSE 8080

ENTRYPOINT ["java", "-jar", "app.jar"]
```

**构建镜像**：
```bash
docker build -t my-app:1.0.0 .
```

**运行容器**：
```bash
docker run -d \
  --name my-app \
  -p 8080:8080 \
  -e SPRING_PROFILES_ACTIVE=prod \
  my-app:1.0.0
```

---

## 总结

Spring Boot 简化了 Spring 应用的开发，主要优势：

1. **自动配置**：根据依赖自动配置
2. **起步依赖**：简化依赖管理
3. **内嵌服务器**：无需外部容器
4. **生产就绪**：提供监控、健康检查
5. **开发效率高**：快速搭建项目

**最佳实践**：
- 使用 `@ConfigurationProperties` 管理配置
- 统一响应格式和异常处理
- 参数验证使用 JSR-303
- 合理使用多环境配置
- 添加 Actuator 监控

**下一步学习**：
- Spring Cloud 微服务
- Spring Security 安全框架
- Spring Data Redis 缓存

