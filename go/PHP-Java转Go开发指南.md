# PHP/Java 转 Go 开发完全指南

> 专为 PHP 和 Java 开发者设计的 Go 语言学习路径，通过对比学习快速掌握 Go 语言

---

## 目录

- [一、核心概念对比](#一核心概念对比)
- [二、语法差异详解](#二语法差异详解)
- [三、面向对象对比](#三面向对象对比)
- [四、错误处理对比](#四错误处理对比)
- [五、并发编程对比](#五并发编程对比)
- [六、Web 开发对比](#六web-开发对比)
- [七、常见陷阱与最佳实践](#七常见陷阱与最佳实践)

---

## 一、核心概念对比

### 1.1 语言特性对比表

| 特性 | PHP | Java | Go |
|-----|-----|------|-----|
| **类型系统** | 动态类型 | 静态类型 | 静态类型 |
| **编译方式** | 解释执行 | 编译为字节码 | 直接编译为机器码 |
| **内存管理** | 引用计数 | GC（垃圾回收） | GC（垃圾回收） |
| **并发模型** | 多进程/多线程 | 多线程 | Goroutine（协程） |
| **面向对象** | 类、继承 | 类、继承、接口 | 结构体、接口（无继承） |
| **异常处理** | try-catch | try-catch | error 返回值 |
| **包管理** | Composer | Maven/Gradle | Go Modules |
| **部署方式** | 需要运行时 | 需要 JVM | 单一可执行文件 |

### 1.2 Hello World 对比

#### PHP 版本
```php
<?php
// PHP 需要 <?php 标签
// 动态类型，无需声明类型
$message = "Hello, World!";
echo $message;

// 函数定义
function greet($name) {
    return "Hello, " . $name;
}

echo greet("PHP");
?>
```

#### Java 版本
```java
// Java 必须在类中定义
// 静态类型，必须声明类型
public class HelloWorld {
    // 程序入口
    public static void main(String[] args) {
        String message = "Hello, World!";
        System.out.println(message);
        
        // 调用方法
        System.out.println(greet("Java"));
    }
    
    // 方法定义
    public static String greet(String name) {
        return "Hello, " + name;
    }
}
```

#### Go 版本
```go
package main  // Go 必须声明包名

import "fmt"  // 导入包

// Go 的入口函数
func main() {
    // 静态类型，但可以类型推断
    message := "Hello, World!"
    fmt.Println(message)
    
    // 调用函数
    fmt.Println(greet("Go"))
}

// 函数定义（返回值类型在后面）
func greet(name string) string {
    return "Hello, " + name
}
```

**关键差异说明**：
1. **Go 没有类**：所有代码都在包（package）中，不需要像 Java 那样必须定义类
2. **类型声明位置**：Go 的类型声明在变量名后面（与 PHP/Java 相反）
3. **简洁性**：Go 没有分号（可选）、没有括号的 if/for 语句
4. **包管理**：Go 使用 package 而不是 namespace（PHP）或 package（Java）

---

## 二、语法差异详解

### 2.1 变量声明

#### PHP 风格
```php
<?php
// PHP 使用 $ 符号
$name = "Alice";           // 动态类型
$age = 25;                 // 自动推断为整型
$price = 99.99;            // 自动推断为浮点型
$isActive = true;          // 布尔型

// 类型声明（PHP 7+）
function getUser(int $id): array {
    return ['id' => $id, 'name' => 'User'];
}

// 常量
define('APP_NAME', 'MyApp');
const VERSION = '1.0.0';
?>
```

#### Java 风格
```java
// Java 必须显式声明类型
String name = "Alice";
int age = 25;
double price = 99.99;
boolean isActive = true;

// 类型推断（Java 10+）
var message = "Hello";  // 推断为 String

// 常量
final String APP_NAME = "MyApp";
public static final String VERSION = "1.0.0";
```

#### Go 风格
```go
// 方式 1：完整声明（类似 Java，但类型在后面）
var name string = "Alice"
var age int = 25
var price float64 = 99.99
var isActive bool = true

// 方式 2：类型推断（类似 PHP）
var message = "Hello"  // 自动推断为 string

// 方式 3：简短声明（最常用，仅限函数内）
username := "Bob"      // := 表示声明并赋值
count := 100          // 自动推断为 int

// 方式 4：批量声明
var (
    host string = "localhost"
    port int    = 8080
    debug bool  = true
)

// 常量（类似 Java 的 final）
const AppName = "MyApp"
const Version = "1.0.0"

// 枚举常量（Go 特有的 iota）
const (
    StatusOK       = 200  // 显式赋值
    StatusNotFound = 404
)

const (
    Sunday = iota  // 0（iota 自动递增）
    Monday         // 1
    Tuesday        // 2
)
```

**重要提示**：
1. **`:=` 是 Go 的特色**：只能在函数内使用，自动推断类型
2. **未使用的变量会报错**：Go 强制你删除未使用的变量（PHP/Java 只是警告）
3. **零值概念**：Go 的变量有默认零值（int=0, string="", bool=false, pointer=nil）

### 2.2 数组与切片

#### PHP 数组（动态、灵活）
```php
<?php
// PHP 的数组非常灵活
$arr = [1, 2, 3, 4, 5];           // 索引数组
$assoc = ['name' => 'Alice', 'age' => 25];  // 关联数组

// 数组操作
array_push($arr, 6);              // 添加元素
$length = count($arr);            // 获取长度
$slice = array_slice($arr, 1, 3); // 切片

// 遍历
foreach ($arr as $value) {
    echo $value;
}

foreach ($assoc as $key => $value) {
    echo "$key: $value";
}
?>
```

#### Java 数组与集合
```java
// Java 数组（固定长度）
int[] arr = {1, 2, 3, 4, 5};
String[] names = new String[10];  // 固定长度

// 动态数组（ArrayList）
List<Integer> list = new ArrayList<>();
list.add(1);
list.add(2);
int size = list.size();

// Map（类似 PHP 关联数组）
Map<String, Object> map = new HashMap<>();
map.put("name", "Alice");
map.put("age", 25);

// 遍历
for (int value : arr) {
    System.out.println(value);
}

for (Map.Entry<String, Object> entry : map.entrySet()) {
    System.out.println(entry.getKey() + ": " + entry.getValue());
}
```

#### Go 数组与切片
```go
// 1. 数组（固定长度，类似 Java 数组）
var arr [5]int = [5]int{1, 2, 3, 4, 5}
arr2 := [3]string{"a", "b", "c"}
arr3 := [...]int{1, 2, 3}  // 自动推断长度

// ⚠️ 注意：Go 的数组是值类型，传递时会复制整个数组
func modifyArray(a [5]int) {
    a[0] = 100  // 不会影响原数组
}

// 2. 切片（动态数组，类似 PHP 数组和 Java ArrayList）
slice := []int{1, 2, 3, 4, 5}  // 注意：没有指定长度
slice = append(slice, 6)       // 添加元素（类似 PHP array_push）
length := len(slice)           // 获取长度
capacity := cap(slice)         // 获取容量

// 切片操作（类似 PHP array_slice）
subSlice := slice[1:4]  // 获取索引 1 到 3 的元素（不包括 4）
// 结果：[2, 3, 4]

// 切片是引用类型，传递时不会复制
func modifySlice(s []int) {
    s[0] = 100  // 会影响原切片
}

// 3. Map（类似 PHP 关联数组和 Java HashMap）
userMap := map[string]interface{}{
    "name": "Alice",
    "age":  25,
}

// Map 操作
userMap["email"] = "alice@example.com"  // 添加
age := userMap["age"]                   // 获取
delete(userMap, "age")                  // 删除

// 检查键是否存在（Go 特有）
if value, exists := userMap["name"]; exists {
    fmt.Println("Name:", value)
}

// 遍历切片
for index, value := range slice {
    fmt.Printf("Index: %d, Value: %d\n", index, value)
}

// 只要值，不要索引
for _, value := range slice {
    fmt.Println(value)
}

// 遍历 Map
for key, value := range userMap {
    fmt.Printf("%s: %v\n", key, value)
}
```

**关键差异**：
1. **数组 vs 切片**：
   - 数组：固定长度，值类型（复制传递）
   - 切片：动态长度，引用类型（引用传递）
   - **推荐使用切片**，数组很少用

2. **切片的底层**：
   ```go
   // 切片由三部分组成
   type slice struct {
       ptr *array  // 指向底层数组的指针
       len int     // 当前长度
       cap int     // 容量
   }
   ```

3. **range 关键字**：Go 特有的遍历方式，返回 (索引, 值) 或 (键, 值)

### 2.3 函数定义

#### PHP 函数
```php
<?php
// 基本函数
function add($a, $b) {
    return $a + $b;
}

// 类型声明（PHP 7+）
function multiply(int $a, int $b): int {
    return $a * $b;
}

// 默认参数
function greet($name = "Guest") {
    return "Hello, $name";
}

// 可变参数
function sum(...$numbers) {
    return array_sum($numbers);
}

// 匿名函数（闭包）
$double = function($x) {
    return $x * 2;
};

// 箭头函数（PHP 7.4+）
$triple = fn($x) => $x * 3;
?>
```

#### Java 方法
```java
// 基本方法
public int add(int a, int b) {
    return a + b;
}

// 方法重载
public int add(int a, int b, int c) {
    return a + b + c;
}

// 可变参数
public int sum(int... numbers) {
    int total = 0;
    for (int num : numbers) {
        total += num;
    }
    return total;
}

// Lambda 表达式（Java 8+）
Function<Integer, Integer> double = x -> x * 2;

// 方法引用
List<String> names = Arrays.asList("Alice", "Bob");
names.forEach(System.out::println);
```

#### Go 函数
```go
// 1. 基本函数（返回值类型在最后）
func add(a int, b int) int {
    return a + b
}

// 相同类型参数可以简写
func multiply(a, b int) int {
    return a * b
}

// 2. 多返回值（Go 特色，PHP/Java 需要返回数组/对象）
func divide(a, b int) (int, error) {
    if b == 0 {
        return 0, errors.New("division by zero")
    }
    return a / b, nil
}

// 使用多返回值
result, err := divide(10, 2)
if err != nil {
    fmt.Println("Error:", err)
} else {
    fmt.Println("Result:", result)
}

// 3. 命名返回值（Go 特有）
func getUser(id int) (name string, age int, err error) {
    // 返回值已经声明，可以直接赋值
    name = "Alice"
    age = 25
    err = nil
    return  // 自动返回 name, age, err
}

// 4. 可变参数（类似 PHP/Java）
func sum(numbers ...int) int {
    total := 0
    for _, num := range numbers {
        total += num
    }
    return total
}

// 调用
sum(1, 2, 3, 4, 5)  // 传递多个参数

// 展开切片
nums := []int{1, 2, 3}
sum(nums...)  // 使用 ... 展开

// 5. 匿名函数（闭包）
double := func(x int) int {
    return x * 2
}

// 立即执行函数
result := func(a, b int) int {
    return a + b
}(10, 20)

// 6. 函数作为参数（高阶函数）
func apply(fn func(int) int, value int) int {
    return fn(value)
}

// 使用
result = apply(double, 5)  // 结果：10

// 7. 延迟执行（defer，Go 特有）
func readFile(filename string) {
    file, err := os.Open(filename)
    if err != nil {
        return
    }
    defer file.Close()  // 函数返回前自动执行
    
    // 读取文件...
}

// defer 的执行顺序（后进先出）
func deferExample() {
    defer fmt.Println("1")
    defer fmt.Println("2")
    defer fmt.Println("3")
    fmt.Println("4")
}
// 输出：4 3 2 1
```

**关键差异**：
1. **多返回值**：Go 的杀手级特性，用于错误处理
2. **命名返回值**：可以提高代码可读性
3. **defer**：确保资源释放，类似 Java 的 try-with-resources
4. **没有方法重载**：Go 不支持同名函数，必须使用不同的函数名

### 2.4 结构体（替代类）

#### PHP 类
```php
<?php
class User {
    // 属性
    private $id;
    private $name;
    private $email;
    
    // 构造函数
    public function __construct($id, $name, $email) {
        $this->id = $id;
        $this->name = $name;
        $this->email = $email;
    }
    
    // Getter
    public function getName() {
        return $this->name;
    }
    
    // Setter
    public function setName($name) {
        $this->name = $name;
    }
    
    // 方法
    public function greet() {
        return "Hello, I'm " . $this->name;
    }
}

// 使用
$user = new User(1, "Alice", "alice@example.com");
echo $user->getName();
echo $user->greet();
?>
```

#### Java 类
```java
public class User {
    // 字段
    private int id;
    private String name;
    private String email;
    
    // 构造函数
    public User(int id, String name, String email) {
        this.id = id;
        this.name = name;
        this.email = email;
    }
    
    // Getter
    public String getName() {
        return name;
    }
    
    // Setter
    public void setName(String name) {
        this.name = name;
    }
    
    // 方法
    public String greet() {
        return "Hello, I'm " + name;
    }
}

// 使用
User user = new User(1, "Alice", "alice@example.com");
System.out.println(user.getName());
System.out.println(user.greet());
```

#### Go 结构体
```go
// 1. 定义结构体（struct）
type User struct {
    // 字段（首字母大写表示公开，小写表示私有）
    ID    int     // 公开字段（类似 public）
    Name  string  // 公开字段
    email string  // 私有字段（类似 private）
}

// 2. 构造函数（Go 惯例：New 开头）
func NewUser(id int, name, email string) *User {
    return &User{
        ID:    id,
        Name:  name,
        email: email,
    }
}

// 3. 方法（接收者在函数名前）
// 值接收者（不会修改原结构体）
func (u User) GetName() string {
    return u.Name
}

// 指针接收者（可以修改原结构体）
func (u *User) SetName(name string) {
    u.Name = name
}

// 方法
func (u User) Greet() string {
    return "Hello, I'm " + u.Name
}

// Getter（Go 风格：直接访问字段，不需要 Get 前缀）
func (u User) Email() string {
    return u.email
}

// 4. 使用结构体
func main() {
    // 方式 1：使用构造函数
    user := NewUser(1, "Alice", "alice@example.com")
    
    // 方式 2：字面量初始化
    user2 := User{
        ID:    2,
        Name:  "Bob",
        email: "bob@example.com",
    }
    
    // 方式 3：部分初始化（其他字段为零值）
    user3 := User{Name: "Charlie"}
    
    // 方式 4：不指定字段名（不推荐）
    user4 := User{3, "David", "david@example.com"}
    
    // 访问字段
    fmt.Println(user.Name)
    
    // 调用方法
    fmt.Println(user.Greet())
    
    // 修改字段
    user.SetName("Alice Smith")
}

// 5. 结构体嵌套（组合）
type Address struct {
    City    string
    Country string
}

type Employee struct {
    User           // 匿名字段（继承 User 的所有字段和方法）
    Address        // 匿名字段
    Department string
}

// 使用嵌套结构体
func main() {
    emp := Employee{
        User: User{
            ID:   1,
            Name: "Alice",
        },
        Address: Address{
            City:    "New York",
            Country: "USA",
        },
        Department: "Engineering",
    }
    
    // 可以直接访问嵌套字段
    fmt.Println(emp.Name)       // 来自 User
    fmt.Println(emp.City)       // 来自 Address
    fmt.Println(emp.Department) // 自己的字段
    
    // 也可以显式访问
    fmt.Println(emp.User.Name)
    fmt.Println(emp.Address.City)
}

// 6. 结构体标签（用于 JSON 序列化等）
type Product struct {
    ID    int     `json:"id"`              // JSON 字段名
    Name  string  `json:"name"`
    Price float64 `json:"price,omitempty"` // 为空时省略
}

// JSON 序列化
func main() {
    product := Product{ID: 1, Name: "Book", Price: 29.99}
    
    // 序列化为 JSON
    jsonData, _ := json.Marshal(product)
    fmt.Println(string(jsonData))
    // 输出：{"id":1,"name":"Book","price":29.99}
    
    // 反序列化
    var p Product
    json.Unmarshal(jsonData, &p)
}
```

**关键差异**：
1. **没有类**：Go 使用结构体（struct）+ 方法（method）
2. **没有构造函数**：使用 `NewXxx` 函数代替
3. **组合优于继承**：Go 使用嵌套结构体实现类似继承的效果
4. **可见性**：首字母大写=公开，小写=私有（包级别）
5. **值 vs 指针接收者**：
   - 值接收者：不修改原结构体，适合小结构体
   - 指针接收者：可修改原结构体，适合大结构体

---

## 三、面向对象对比

### 3.1 接口实现

#### PHP 接口
```php
<?php
interface PaymentInterface {
    public function pay($amount);
    public function refund($amount);
}

class CreditCard implements PaymentInterface {
    public function pay($amount) {
        echo "Paid $amount with credit card";
    }
    
    public function refund($amount) {
        echo "Refunded $amount to credit card";
    }
}

// 使用
function processPayment(PaymentInterface $payment, $amount) {
    $payment->pay($amount);
}

$card = new CreditCard();
processPayment($card, 100);
?>
```

#### Java 接口
```java
interface Payment {
    void pay(double amount);
    void refund(double amount);
}

class CreditCard implements Payment {
    @Override
    public void pay(double amount) {
        System.out.println("Paid " + amount + " with credit card");
    }
    
    @Override
    public void refund(double amount) {
        System.out.println("Refunded " + amount + " to credit card");
    }
}

// 使用
public void processPayment(Payment payment, double amount) {
    payment.pay(amount);
}

Payment card = new CreditCard();
processPayment(card, 100);
```

#### Go 接口（隐式实现）
```go
// 1. 定义接口
type Payment interface {
    Pay(amount float64) error
    Refund(amount float64) error
}

// 2. 实现接口（无需显式声明 implements）
type CreditCard struct {
    CardNumber string
    Balance    float64
}

// 只要实现了接口的所有方法，就自动实现了接口
func (c *CreditCard) Pay(amount float64) error {
    if c.Balance < amount {
        return errors.New("insufficient balance")
    }
    c.Balance -= amount
    fmt.Printf("Paid %.2f with credit card\n", amount)
    return nil
}

func (c *CreditCard) Refund(amount float64) error {
    c.Balance += amount
    fmt.Printf("Refunded %.2f to credit card\n", amount)
    return nil
}

// 3. 使用接口
func processPayment(payment Payment, amount float64) error {
    return payment.Pay(amount)
}

func main() {
    card := &CreditCard{
        CardNumber: "1234-5678",
        Balance:    1000,
    }
    
    // CreditCard 自动满足 Payment 接口
    processPayment(card, 100)
}

// 4. 空接口（interface{}）- 类似 PHP 的 mixed 或 Java 的 Object
func printAnything(value interface{}) {
    fmt.Println(value)
}

printAnything(123)
printAnything("hello")
printAnything([]int{1, 2, 3})

// 5. 类型断言（检查接口的实际类型）
func checkType(value interface{}) {
    // 方式 1：单个类型断言
    if str, ok := value.(string); ok {
        fmt.Println("It's a string:", str)
    }
    
    // 方式 2：类型开关（Go 特有）
    switch v := value.(type) {
    case string:
        fmt.Println("String:", v)
    case int:
        fmt.Println("Integer:", v)
    case []int:
        fmt.Println("Int slice:", v)
    default:
        fmt.Println("Unknown type")
    }
}

// 6. 接口组合
type Reader interface {
    Read(p []byte) (n int, err error)
}

type Writer interface {
    Write(p []byte) (n int, err error)
}

// 组合接口
type ReadWriter interface {
    Reader
    Writer
}

// 7. 常用的标准库接口
// Stringer 接口（类似 Java 的 toString()）
type Stringer interface {
    String() string
}

func (c CreditCard) String() string {
    return fmt.Sprintf("Card: %s, Balance: %.2f", c.CardNumber, c.Balance)
}

// 现在可以直接打印
fmt.Println(card)  // 自动调用 String() 方法
```

**关键差异**：
1. **隐式实现**：Go 的接口不需要显式声明 `implements`，只要实现了所有方法就自动满足接口
2. **鸭子类型**："如果它走起来像鸭子，叫起来像鸭子，那它就是鸭子"
3. **接口组合**：可以组合多个接口形成新接口
4. **空接口**：`interface{}` 可以接受任何类型（Go 1.18+ 可以用 `any`）

### 3.2 继承 vs 组合

#### PHP 继承
```php
<?php
class Animal {
    protected $name;
    
    public function __construct($name) {
        $this->name = $name;
    }
    
    public function speak() {
        return "Some sound";
    }
}

class Dog extends Animal {
    public function speak() {
        return "Woof!";
    }
    
    public function fetch() {
        return "$this->name is fetching";
    }
}

$dog = new Dog("Buddy");
echo $dog->speak();   // Woof!
echo $dog->fetch();   // Buddy is fetching
?>
```

#### Java 继承
```java
class Animal {
    protected String name;
    
    public Animal(String name) {
        this.name = name;
    }
    
    public String speak() {
        return "Some sound";
    }
}

class Dog extends Animal {
    public Dog(String name) {
        super(name);
    }
    
    @Override
    public String speak() {
        return "Woof!";
    }
    
    public String fetch() {
        return name + " is fetching";
    }
}

Dog dog = new Dog("Buddy");
System.out.println(dog.speak());  // Woof!
System.out.println(dog.fetch());  // Buddy is fetching
```

#### Go 组合（没有继承）
```go
// Go 没有继承，使用组合（Composition）

// 1. 基础结构体
type Animal struct {
    Name string
}

func (a Animal) Speak() string {
    return "Some sound"
}

// 2. 组合方式 1：嵌入匿名字段
type Dog struct {
    Animal  // 嵌入 Animal（类似继承）
}

// 重写方法
func (d Dog) Speak() string {
    return "Woof!"
}

// 新增方法
func (d Dog) Fetch() string {
    return d.Name + " is fetching"
}

func main() {
    dog := Dog{
        Animal: Animal{Name: "Buddy"},
    }
    
    // 可以直接访问 Animal 的字段
    fmt.Println(dog.Name)  // Buddy
    
    // 调用重写的方法
    fmt.Println(dog.Speak())  // Woof!
    
    // 调用新方法
    fmt.Println(dog.Fetch())  // Buddy is fetching
    
    // 也可以调用原始方法
    fmt.Println(dog.Animal.Speak())  // Some sound
}

// 3. 组合方式 2：显式字段
type Cat struct {
    animal Animal  // 显式字段名
    Lives  int
}

func (c Cat) Speak() string {
    return "Meow!"
}

func main() {
    cat := Cat{
        animal: Animal{Name: "Whiskers"},
        Lives:  9,
    }
    
    // 必须通过字段名访问
    fmt.Println(cat.animal.Name)  // Whiskers
    fmt.Println(cat.Speak())      // Meow!
}

// 4. 接口实现多态
type Speaker interface {
    Speak() string
}

func makeSound(s Speaker) {
    fmt.Println(s.Speak())
}

func main() {
    dog := Dog{Animal: Animal{Name: "Buddy"}}
    cat := Cat{animal: Animal{Name: "Whiskers"}}
    
    makeSound(dog)  // Woof!
    makeSound(cat)  // Meow!
}
```

**关键差异**：
1. **Go 没有继承**：使用组合（Composition over Inheritance）
2. **匿名字段**：嵌入结构体，可以直接访问其字段和方法
3. **方法重写**：定义同名方法即可
4. **多态**：通过接口实现

---

## 四、错误处理对比

### 4.1 异常处理

#### PHP 异常
```php
<?php
try {
    $file = fopen("file.txt", "r");
    if (!$file) {
        throw new Exception("File not found");
    }
    // 读取文件...
    fclose($file);
} catch (Exception $e) {
    echo "Error: " . $e->getMessage();
} finally {
    // 清理资源
}
?>
```

#### Java 异常
```java
try {
    FileReader file = new FileReader("file.txt");
    // 读取文件...
    file.close();
} catch (FileNotFoundException e) {
    System.out.println("File not found: " + e.getMessage());
} catch (IOException e) {
    System.out.println("IO error: " + e.getMessage());
} finally {
    // 清理资源
}

// Java 7+ try-with-resources
try (FileReader file = new FileReader("file.txt")) {
    // 读取文件...
} catch (IOException e) {
    System.out.println("Error: " + e.getMessage());
}
```

#### Go 错误处理（无异常）
```go
// Go 没有 try-catch，使用返回值处理错误

// 1. 基本错误处理
func readFile(filename string) ([]byte, error) {
    file, err := os.Open(filename)
    if err != nil {
        // 返回错误
        return nil, err
    }
    defer file.Close()  // 确保文件关闭
    
    data, err := ioutil.ReadAll(file)
    if err != nil {
        return nil, err
    }
    
    return data, nil
}

// 使用
func main() {
    data, err := readFile("file.txt")
    if err != nil {
        fmt.Println("Error:", err)
        return
    }
    fmt.Println("Data:", string(data))
}

// 2. 自定义错误
type FileError struct {
    Filename string
    Err      error
}

func (e *FileError) Error() string {
    return fmt.Sprintf("file error [%s]: %v", e.Filename, e.Err)
}

func readFileCustom(filename string) ([]byte, error) {
    file, err := os.Open(filename)
    if err != nil {
        return nil, &FileError{
            Filename: filename,
            Err:      err,
        }
    }
    defer file.Close()
    
    return ioutil.ReadAll(file)
}

// 3. 错误包装（Go 1.13+）
import "fmt"

func processFile(filename string) error {
    data, err := readFile(filename)
    if err != nil {
        // 包装错误，添加上下文
        return fmt.Errorf("failed to process file: %w", err)
    }
    
    // 处理数据...
    return nil
}

// 4. 错误检查
func main() {
    err := processFile("file.txt")
    if err != nil {
        // 检查是否是特定错误
        if errors.Is(err, os.ErrNotExist) {
            fmt.Println("File does not exist")
        }
        
        // 检查错误类型
        var fileErr *FileError
        if errors.As(err, &fileErr) {
            fmt.Println("File error:", fileErr.Filename)
        }
    }
}

// 5. panic 和 recover（类似异常，但很少使用）
func riskyOperation() {
    defer func() {
        if r := recover(); r != nil {
            fmt.Println("Recovered from panic:", r)
        }
    }()
    
    // 触发 panic
    panic("something went wrong")
}

// 6. 错误处理最佳实践
// ✅ 推荐：立即检查错误
data, err := readFile("file.txt")
if err != nil {
    return err
}

// ❌ 不推荐：忽略错误
data, _ := readFile("file.txt")  // 不要这样做！

// ✅ 推荐：包装错误，添加上下文
if err != nil {
    return fmt.Errorf("failed to read config: %w", err)
}

// ✅ 推荐：使用 defer 确保资源释放
func processData() error {
    file, err := os.Open("data.txt")
    if err != nil {
        return err
    }
    defer file.Close()  // 函数返回前自动关闭
    
    // 处理文件...
    return nil
}
```

**关键差异**：
1. **没有异常**：Go 使用返回值传递错误
2. **显式检查**：必须显式检查每个错误（编译器不强制，但是惯例）
3. **defer**：确保资源释放，类似 finally
4. **panic/recover**：类似异常，但只用于不可恢复的错误

### 4.2 错误处理模式对比

| 场景 | PHP/Java | Go |
|-----|----------|-----|
| **文件不存在** | 抛出异常 | 返回 `os.ErrNotExist` |
| **网络超时** | 抛出异常 | 返回 `context.DeadlineExceeded` |
| **数据库错误** | 抛出异常 | 返回 `sql.ErrNoRows` |
| **参数错误** | 抛出异常 | 返回自定义 error |
| **程序崩溃** | 未捕获异常 | panic（很少使用） |

---

## 五、并发编程对比

### 5.1 并发模型对比

#### PHP 并发（多进程/多线程）
```php
<?php
// PHP 传统上使用多进程（pcntl）或多线程（pthreads）

// 方式 1：多进程（需要 pcntl 扩展）
$pid = pcntl_fork();
if ($pid == -1) {
    die('Fork failed');
} elseif ($pid) {
    // 父进程
    echo "Parent process\n";
    pcntl_wait($status);
} else {
    // 子进程
    echo "Child process\n";
    exit(0);
}

// 方式 2：使用 ReactPHP（异步IO）
$loop = React\EventLoop\Factory::create();

$loop->addTimer(1, function () {
    echo "Task 1\n";
});

$loop->addTimer(2, function () {
    echo "Task 2\n";
});

$loop->run();
?>
```

#### Java 并发（多线程）
```java
// 方式 1：继承 Thread
class MyThread extends Thread {
    public void run() {
        System.out.println("Thread running");
    }
}

MyThread thread = new MyThread();
thread.start();

// 方式 2：实现 Runnable
Runnable task = () -> {
    System.out.println("Task running");
};

Thread thread = new Thread(task);
thread.start();

// 方式 3：使用线程池
ExecutorService executor = Executors.newFixedThreadPool(10);

executor.submit(() -> {
    System.out.println("Task 1");
});

executor.submit(() -> {
    System.out.println("Task 2");
});

executor.shutdown();

// 方式 4：CompletableFuture（Java 8+）
CompletableFuture.supplyAsync(() -> {
    return "Result";
}).thenAccept(result -> {
    System.out.println(result);
});
```

#### Go 并发（Goroutine）
```go
// 1. 基本 Goroutine（极其轻量，类似协程）
func main() {
    // 启动 goroutine（只需要 go 关键字）
    go func() {
        fmt.Println("Goroutine 1")
    }()
    
    go func() {
        fmt.Println("Goroutine 2")
    }()
    
    // 等待 goroutine 完成（简单方式）
    time.Sleep(time.Second)
}

// 2. 使用 WaitGroup（推荐方式）
func main() {
    var wg sync.WaitGroup
    
    // 启动 3 个 goroutine
    for i := 0; i < 3; i++ {
        wg.Add(1)  // 计数器 +1
        
        go func(id int) {
            defer wg.Done()  // 完成时计数器 -1
            
            fmt.Printf("Goroutine %d running\n", id)
            time.Sleep(time.Second)
        }(i)
    }
    
    // 等待所有 goroutine 完成
    wg.Wait()
    fmt.Println("All goroutines finished")
}

// 3. Channel（goroutine 之间通信）
func main() {
    // 创建 channel
    ch := make(chan string)
    
    // 发送数据（在 goroutine 中）
    go func() {
        ch <- "Hello from goroutine"  // 发送数据
    }()
    
    // 接收数据
    msg := <-ch  // 阻塞，直到接收到数据
    fmt.Println(msg)
}

// 4. 缓冲 Channel
func main() {
    // 创建容量为 3 的缓冲 channel
    ch := make(chan int, 3)
    
    // 发送数据（不会阻塞，直到缓冲区满）
    ch <- 1
    ch <- 2
    ch <- 3
    
    // 接收数据
    fmt.Println(<-ch)  // 1
    fmt.Println(<-ch)  // 2
    fmt.Println(<-ch)  // 3
}

// 5. Select（多路复用，类似 switch）
func main() {
    ch1 := make(chan string)
    ch2 := make(chan string)
    
    go func() {
        time.Sleep(1 * time.Second)
        ch1 <- "from ch1"
    }()
    
    go func() {
        time.Sleep(2 * time.Second)
        ch2 <- "from ch2"
    }()
    
    // select 会阻塞，直到某个 case 可以执行
    for i := 0; i < 2; i++ {
        select {
        case msg1 := <-ch1:
            fmt.Println("Received:", msg1)
        case msg2 := <-ch2:
            fmt.Println("Received:", msg2)
        case <-time.After(3 * time.Second):
            fmt.Println("Timeout")
        }
    }
}

// 6. 关闭 Channel
func producer(ch chan int) {
    for i := 0; i < 5; i++ {
        ch <- i
    }
    close(ch)  // 关闭 channel
}

func consumer(ch chan int) {
    // range 会自动处理 channel 关闭
    for num := range ch {
        fmt.Println("Received:", num)
    }
}

func main() {
    ch := make(chan int)
    
    go producer(ch)
    consumer(ch)
}

// 7. 单向 Channel（限制读写）
func send(ch chan<- int) {  // 只能发送
    ch <- 42
}

func receive(ch <-chan int) {  // 只能接收
    num := <-ch
    fmt.Println(num)
}

// 8. Context（控制 goroutine 生命周期）
func worker(ctx context.Context, id int) {
    for {
        select {
        case <-ctx.Done():  // 收到取消信号
            fmt.Printf("Worker %d stopped\n", id)
            return
        default:
            fmt.Printf("Worker %d working\n", id)
            time.Sleep(time.Second)
        }
    }
}

func main() {
    ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
    defer cancel()
    
    for i := 0; i < 3; i++ {
        go worker(ctx, i)
    }
    
    time.Sleep(5 * time.Second)
}

// 9. 并发安全（Mutex）
type Counter struct {
    mu    sync.Mutex
    value int
}

func (c *Counter) Increment() {
    c.mu.Lock()         // 加锁
    defer c.mu.Unlock() // 解锁
    c.value++
}

func (c *Counter) Value() int {
    c.mu.Lock()
    defer c.mu.Unlock()
    return c.value
}

func main() {
    counter := &Counter{}
    var wg sync.WaitGroup
    
    // 启动 100 个 goroutine 同时增加计数
    for i := 0; i < 100; i++ {
        wg.Add(1)
        go func() {
            defer wg.Done()
            counter.Increment()
        }()
    }
    
    wg.Wait()
    fmt.Println("Final count:", counter.Value())  // 100
}

// 10. 原子操作（更高效）
func main() {
    var counter int64
    var wg sync.WaitGroup
    
    for i := 0; i < 100; i++ {
        wg.Add(1)
        go func() {
            defer wg.Done()
            atomic.AddInt64(&counter, 1)  // 原子操作
        }()
    }
    
    wg.Wait()
    fmt.Println("Final count:", counter)  // 100
}
```

**关键差异**：
1. **Goroutine 极其轻量**：
   - PHP 线程：几 MB 内存
   - Java 线程：1-2 MB 内存
   - Go Goroutine：2 KB 内存（可以轻松创建数万个）

2. **Channel 通信**：
   - Go 哲学："不要通过共享内存来通信，而要通过通信来共享内存"
   - Channel 是类型安全的队列

3. **简洁的语法**：
   - 启动 goroutine：`go func()`
   - 无需管理线程池

### 5.2 并发模式对比

#### 生产者-消费者模式

**Java 实现**：
```java
BlockingQueue<Integer> queue = new LinkedBlockingQueue<>(10);

// 生产者
new Thread(() -> {
    for (int i = 0; i < 10; i++) {
        queue.put(i);
    }
}).start();

// 消费者
new Thread(() -> {
    while (true) {
        Integer item = queue.take();
        System.out.println(item);
    }
}).start();
```

**Go 实现**：
```go
func main() {
    queue := make(chan int, 10)
    
    // 生产者
    go func() {
        for i := 0; i < 10; i++ {
            queue <- i
        }
        close(queue)
    }()
    
    // 消费者
    for item := range queue {
        fmt.Println(item)
    }
}
```

---

## 六、Web 开发对比

### 6.1 HTTP 服务器

#### PHP（传统方式）
```php
<?php
// PHP 通常运行在 Apache/Nginx + PHP-FPM

// 路由（使用框架，如 Laravel）
Route::get('/users/{id}', function ($id) {
    $user = User::find($id);
    return response()->json($user);
});

Route::post('/users', function (Request $request) {
    $user = User::create($request->all());
    return response()->json($user, 201);
});
?>
```

#### Java（Spring Boot）
```java
@RestController
@RequestMapping("/users")
public class UserController {
    
    @GetMapping("/{id}")
    public ResponseEntity<User> getUser(@PathVariable Long id) {
        User user = userService.findById(id);
        return ResponseEntity.ok(user);
    }
    
    @PostMapping
    public ResponseEntity<User> createUser(@RequestBody User user) {
        User created = userService.create(user);
        return ResponseEntity.status(201).body(created);
    }
}
```

#### Go（标准库）
```go
package main

import (
    "encoding/json"
    "net/http"
    "strconv"
)

// User 结构体
type User struct {
    ID   int    `json:"id"`
    Name string `json:"name"`
}

// 获取用户
func getUser(w http.ResponseWriter, r *http.Request) {
    // 获取 URL 参数
    idStr := r.URL.Query().Get("id")
    id, _ := strconv.Atoi(idStr)
    
    // 模拟数据库查询
    user := User{ID: id, Name: "Alice"}
    
    // 返回 JSON
    w.Header().Set("Content-Type", "application/json")
    json.NewEncoder(w).Encode(user)
}

// 创建用户
func createUser(w http.ResponseWriter, r *http.Request) {
    // 解析 JSON
    var user User
    json.NewDecoder(r.Body).Decode(&user)
    
    // 模拟保存
    user.ID = 1
    
    // 返回 JSON
    w.Header().Set("Content-Type", "application/json")
    w.WriteHeader(http.StatusCreated)
    json.NewEncoder(w).Encode(user)
}

func main() {
    // 注册路由
    http.HandleFunc("/users", func(w http.ResponseWriter, r *http.Request) {
        switch r.Method {
        case "GET":
            getUser(w, r)
        case "POST":
            createUser(w, r)
        default:
            w.WriteHeader(http.StatusMethodNotAllowed)
        }
    })
    
    // 启动服务器
    http.ListenAndServe(":8080", nil)
}
```

#### Go（Gin 框架，推荐）
```go
package main

import (
    "github.com/gin-gonic/gin"
    "net/http"
)

type User struct {
    ID   int    `json:"id"`
    Name string `json:"name"`
}

func main() {
    // 创建路由
    r := gin.Default()
    
    // GET 请求
    r.GET("/users/:id", func(c *gin.Context) {
        // 获取路径参数
        id := c.Param("id")
        
        // 返回 JSON
        c.JSON(http.StatusOK, gin.H{
            "id":   id,
            "name": "Alice",
        })
    })
    
    // POST 请求
    r.POST("/users", func(c *gin.Context) {
        var user User
        
        // 绑定 JSON
        if err := c.ShouldBindJSON(&user); err != nil {
            c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
            return
        }
        
        // 模拟保存
        user.ID = 1
        
        // 返回 JSON
        c.JSON(http.StatusCreated, user)
    })
    
    // 中间件
    r.Use(func(c *gin.Context) {
        // 日志
        println("Request:", c.Request.URL.Path)
        c.Next()
    })
    
    // 启动服务器
    r.Run(":8080")
}
```

### 6.2 数据库操作

#### PHP（PDO/Eloquent）
```php
<?php
// PDO
$pdo = new PDO('mysql:host=localhost;dbname=test', 'user', 'pass');
$stmt = $pdo->prepare('SELECT * FROM users WHERE id = ?');
$stmt->execute([$id]);
$user = $stmt->fetch(PDO::FETCH_ASSOC);

// Eloquent ORM
$user = User::find($id);
$user->name = 'New Name';
$user->save();

// 查询构造器
$users = DB::table('users')
    ->where('age', '>', 18)
    ->orderBy('name')
    ->get();
?>
```

#### Java（JDBC/JPA）
```java
// JDBC
Connection conn = DriverManager.getConnection(url, user, password);
PreparedStatement stmt = conn.prepareStatement("SELECT * FROM users WHERE id = ?");
stmt.setInt(1, id);
ResultSet rs = stmt.executeQuery();

// JPA
@Entity
public class User {
    @Id
    @GeneratedValue
    private Long id;
    private String name;
}

User user = entityManager.find(User.class, id);
user.setName("New Name");
entityManager.persist(user);
```

#### Go（database/sql + GORM）
```go
// 1. 标准库 database/sql
import (
    "database/sql"
    _ "github.com/go-sql-driver/mysql"
)

func main() {
    // 连接数据库
    db, err := sql.Open("mysql", "user:pass@tcp(localhost:3306)/test")
    if err != nil {
        panic(err)
    }
    defer db.Close()
    
    // 查询单行
    var user User
    err = db.QueryRow("SELECT id, name FROM users WHERE id = ?", 1).Scan(&user.ID, &user.Name)
    if err != nil {
        if err == sql.ErrNoRows {
            fmt.Println("User not found")
        }
        return
    }
    
    // 查询多行
    rows, err := db.Query("SELECT id, name FROM users WHERE age > ?", 18)
    if err != nil {
        panic(err)
    }
    defer rows.Close()
    
    var users []User
    for rows.Next() {
        var u User
        if err := rows.Scan(&u.ID, &u.Name); err != nil {
            panic(err)
        }
        users = append(users, u)
    }
    
    // 插入数据
    result, err := db.Exec("INSERT INTO users (name, age) VALUES (?, ?)", "Alice", 25)
    if err != nil {
        panic(err)
    }
    
    lastID, _ := result.LastInsertId()
    rowsAffected, _ := result.RowsAffected()
}

// 2. GORM（ORM 框架，类似 Eloquent）
import "gorm.io/gorm"

type User struct {
    ID   uint   `gorm:"primaryKey"`
    Name string `gorm:"size:100"`
    Age  int
}

func main() {
    // 连接数据库
    db, err := gorm.Open(mysql.Open(dsn), &gorm.Config{})
    if err != nil {
        panic(err)
    }
    
    // 自动迁移
    db.AutoMigrate(&User{})
    
    // 创建
    user := User{Name: "Alice", Age: 25}
    db.Create(&user)
    
    // 查询
    var u User
    db.First(&u, 1)  // 根据主键查询
    db.First(&u, "name = ?", "Alice")  // 条件查询
    
    // 更新
    db.Model(&u).Update("name", "Bob")
    db.Model(&u).Updates(User{Name: "Bob", Age: 30})
    
    // 删除
    db.Delete(&u, 1)
    
    // 查询多条
    var users []User
    db.Where("age > ?", 18).Order("name").Find(&users)
    
    // 分页
    db.Limit(10).Offset(20).Find(&users)
    
    // 关联查询
    type Order struct {
        ID     uint
        UserID uint
        User   User `gorm:"foreignKey:UserID"`
    }
    
    var order Order
    db.Preload("User").First(&order)
}
```

**关键差异**：
1. **显式错误处理**：Go 的每个数据库操作都返回 error
2. **Scan 方法**：需要手动将结果扫描到变量
3. **GORM**：提供类似 Eloquent 的 ORM 体验

---

## 七、常见陷阱与最佳实践

### 7.1 常见错误

#### 1. 循环变量捕获（Goroutine）
```go
// ❌ 错误：所有 goroutine 都会打印 5
for i := 0; i < 5; i++ {
    go func() {
        fmt.Println(i)  // 捕获的是变量 i 的引用
    }()
}

// ✅ 正确：传递参数
for i := 0; i < 5; i++ {
    go func(id int) {
        fmt.Println(id)
    }(i)
}

// ✅ 正确：使用局部变量
for i := 0; i < 5; i++ {
    i := i  // 创建新变量
    go func() {
        fmt.Println(i)
    }()
}
```

#### 2. Slice 陷阱
```go
// ❌ 错误：修改切片会影响原数组
arr := [5]int{1, 2, 3, 4, 5}
slice := arr[1:3]  // [2, 3]
slice[0] = 100
fmt.Println(arr)  // [1, 100, 3, 4, 5]

// ✅ 正确：复制切片
slice := make([]int, len(arr[1:3]))
copy(slice, arr[1:3])
slice[0] = 100
fmt.Println(arr)  // [1, 2, 3, 4, 5]
```

#### 3. Map 并发读写
```go
// ❌ 错误：并发读写 map 会 panic
m := make(map[int]int)

go func() {
    for i := 0; i < 100; i++ {
        m[i] = i
    }
}()

go func() {
    for i := 0; i < 100; i++ {
        _ = m[i]
    }
}()

// ✅ 正确：使用 sync.Map
var m sync.Map

go func() {
    for i := 0; i < 100; i++ {
        m.Store(i, i)
    }
}()

go func() {
    for i := 0; i < 100; i++ {
        m.Load(i)
    }
}()

// ✅ 正确：使用 Mutex
type SafeMap struct {
    mu sync.RWMutex
    m  map[int]int
}

func (sm *SafeMap) Set(key, value int) {
    sm.mu.Lock()
    defer sm.mu.Unlock()
    sm.m[key] = value
}

func (sm *SafeMap) Get(key int) int {
    sm.mu.RLock()
    defer sm.mu.RUnlock()
    return sm.m[key]
}
```

#### 4. 指针 vs 值
```go
// ❌ 错误：值接收者不会修改原结构体
type User struct {
    Name string
}

func (u User) SetName(name string) {
    u.Name = name  // 只修改副本
}

user := User{Name: "Alice"}
user.SetName("Bob")
fmt.Println(user.Name)  // Alice（未修改）

// ✅ 正确：指针接收者
func (u *User) SetName(name string) {
    u.Name = name  // 修改原结构体
}

user := User{Name: "Alice"}
user.SetName("Bob")
fmt.Println(user.Name)  // Bob（已修改）
```

### 7.2 最佳实践

#### 1. 错误处理
```go
// ✅ 推荐：立即检查错误
file, err := os.Open("file.txt")
if err != nil {
    return fmt.Errorf("failed to open file: %w", err)
}
defer file.Close()

// ❌ 不推荐：忽略错误
file, _ := os.Open("file.txt")
```

#### 2. 使用 Context
```go
// ✅ 推荐：传递 context
func fetchData(ctx context.Context, url string) ([]byte, error) {
    req, err := http.NewRequestWithContext(ctx, "GET", url, nil)
    if err != nil {
        return nil, err
    }
    
    resp, err := http.DefaultClient.Do(req)
    if err != nil {
        return nil, err
    }
    defer resp.Body.Close()
    
    return ioutil.ReadAll(resp.Body)
}

// 使用
ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
defer cancel()

data, err := fetchData(ctx, "https://api.example.com")
```

#### 3. 接口设计
```go
// ✅ 推荐：小接口
type Reader interface {
    Read(p []byte) (n int, err error)
}

type Writer interface {
    Write(p []byte) (n int, err error)
}

// ❌ 不推荐：大接口
type FileOperations interface {
    Read(p []byte) (n int, err error)
    Write(p []byte) (n int, err error)
    Close() error
    Seek(offset int64, whence int) (int64, error)
    // ... 更多方法
}
```

#### 4. 命名规范
```go
// ✅ 推荐：简洁的命名
func (u *User) Save() error {
    // ...
}

// ❌ 不推荐：冗余的命名
func (u *User) SaveUser() error {  // User 已经在接收者中
    // ...
}

// ✅ 推荐：缩写常见词
var (
    db   *sql.DB      // database
    ctx  context.Context
    req  *http.Request
    resp *http.Response
)
```

---

## 八、学习路径建议

### 8.1 第一阶段：基础语法（1-2周）
1. 变量、常量、数据类型
2. 函数、结构体、方法
3. 数组、切片、Map
4. 接口、错误处理

### 8.2 第二阶段：并发编程（2-3周）
1. Goroutine 基础
2. Channel 通信
3. Select 多路复用
4. Context 控制
5. 并发安全（Mutex、原子操作）

### 8.3 第三阶段：Web 开发（2-3周）
1. HTTP 标准库
2. Gin/Echo 框架
3. 数据库操作（GORM）
4. RESTful API 设计
5. 中间件开发

### 8.4 第四阶段：进阶主题（持续学习）
1. 微服务架构（gRPC、go-zero）
2. 性能优化（pprof、trace）
3. 测试与基准测试
4. 部署与运维

---

## 九、快速参考表

### 9.1 语法对照表

| 概念 | PHP | Java | Go |
|-----|-----|------|-----|
| **变量声明** | `$name = "value"` | `String name = "value"` | `name := "value"` |
| **常量** | `define('NAME', 'value')` | `final String NAME = "value"` | `const Name = "value"` |
| **数组** | `$arr = [1, 2, 3]` | `int[] arr = {1, 2, 3}` | `arr := []int{1, 2, 3}` |
| **关联数组** | `$map = ['key' => 'value']` | `Map<String, String> map` | `map[string]string` |
| **函数** | `function name($param)` | `public void name(String param)` | `func name(param string)` |
| **类/结构体** | `class User {}` | `class User {}` | `type User struct {}` |
| **继承** | `class Dog extends Animal` | `class Dog extends Animal` | 使用组合 |
| **接口** | `implements Interface` | `implements Interface` | 隐式实现 |
| **异常** | `try-catch` | `try-catch` | 返回 error |
| **并发** | 多进程/多线程 | 多线程 | Goroutine |

### 9.2 常用包对照

| 功能 | PHP | Java | Go |
|-----|-----|------|-----|
| **HTTP 客户端** | `file_get_contents()` | `HttpClient` | `net/http` |
| **HTTP 服务器** | Apache/Nginx | Spring Boot | `net/http`, Gin |
| **JSON** | `json_encode/decode` | `Jackson`, `Gson` | `encoding/json` |
| **数据库** | PDO | JDBC | `database/sql` |
| **ORM** | Eloquent | Hibernate | GORM |
| **日志** | `error_log()` | Log4j, SLF4J | `log`, `logrus` |
| **测试** | PHPUnit | JUnit | `testing` |
| **Redis** | Predis | Jedis | `go-redis` |

---

## 十、总结

### Go 的优势
1. **简洁**：语法简单，易于学习
2. **高效**：编译速度快，运行性能好
3. **并发**：Goroutine 轻量高效
4. **部署**：单一可执行文件，无依赖
5. **工具链**：完善的工具链（go fmt, go test, go mod）

### Go 的劣势
1. **泛型**：Go 1.18 才引入泛型（相对较晚）
2. **错误处理**：显式错误处理较繁琐
3. **包管理**：相比 Composer/Maven 较简单
4. **生态**：某些领域生态不如 PHP/Java 成熟

### 转型建议
1. **忘记类**：Go 没有类，使用结构体 + 接口
2. **拥抱错误**：习惯显式错误处理
3. **理解并发**：Goroutine 和 Channel 是核心
4. **简洁为美**：Go 推崇简洁，避免过度设计
5. **多写代码**：实践是最好的老师

---

**祝你学习愉快！从 PHP/Java 到 Go 的转型之路并不遥远！**


