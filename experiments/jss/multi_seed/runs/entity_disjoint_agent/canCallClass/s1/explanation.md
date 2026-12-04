## 规则解释

### 逻辑规则

```prolog
canCallClass(A,B) :- containsMethod(A,V1),callsMethod(V1,V2),containsMethod(B,V2) [0.980].
```

### 概要级解释

该规则根据方法调用关系推断类或包之间的允许调用关系。

### 详细级解释

- `containsMethod(A, V1)`: 一个类声明或包含某个方法。
- `callsMethod(V1, V2)`: 一个方法调用另一个方法。
- `containsMethod(B, V2)`: 一个类声明或包含某个方法。

### 示例级解释模板

若规则头中的变量被一个具体正例替换，则系统会在背景事实中寻找规则体里所有关系是否同时成立；如果全部成立，该正例被规则覆盖。

### 统计解释

该规则在当前样例上的 precision=1.000, recall=1.000, accuracy=1.000, F1=1.000。反馈标签为 `consistent`。
