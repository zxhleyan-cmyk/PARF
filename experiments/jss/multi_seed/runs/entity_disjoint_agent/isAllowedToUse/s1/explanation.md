## 规则解释

### 逻辑规则

```prolog
isAllowedToUse(A,B) :- containsClass(A,V1),importsClass(V1,V2),containsClass(B,V2) [0.934].
```

### 概要级解释

如果包 A 中的某个类依赖或导入了包 B 中的某个类，则可以归纳出包 A 被允许使用包 B。

### 详细级解释

- `containsClass(A, V1)`: 一个包包含某个类。
- `importsClass(V1, V2)`: 一个类导入另一个类。
- `containsClass(B, V2)`: 一个包包含某个类。

### 示例级解释模板

若规则头中的变量被一个具体正例替换，则系统会在背景事实中寻找规则体里所有关系是否同时成立；如果全部成立，该正例被规则覆盖。

### 统计解释

该规则在当前样例上的 precision=1.000, recall=0.900, accuracy=0.967, F1=0.947。反馈标签为 `too_specific`。
