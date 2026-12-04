## 规则解释

### 逻辑规则

```prolog
overridesMethod(A,B) :- containsMethod(V1,A),inheritsClass(V1,V2),containsMethod(V2,B),methodName(A,C1),methodName(B,C1) [0.944].
```

### 概要级解释

该规则根据继承结构推断架构约束。

### 详细级解释

- `containsMethod(V1, A)`: 一个类声明或包含某个方法。
- `inheritsClass(V1, V2)`: 一个类继承另一个类。
- `containsMethod(V2, B)`: 一个类声明或包含某个方法。
- `methodName(A, C1)`: 谓词 methodName/2。
- `methodName(B, C1)`: 谓词 methodName/2。

### 示例级解释模板

若规则头中的变量被一个具体正例替换，则系统会在背景事实中寻找规则体里所有关系是否同时成立；如果全部成立，该正例被规则覆盖。

### 统计解释

该规则在当前样例上的 precision=1.000, recall=1.000, accuracy=1.000, F1=1.000。反馈标签为 `consistent`。
