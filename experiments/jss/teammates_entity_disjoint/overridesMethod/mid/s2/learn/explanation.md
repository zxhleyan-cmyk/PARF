## 规则解释

### 逻辑规则

```prolog
overridesMethod(A,B) :- containsMethod(V1,A),containsClass(V2,V1),containsClass(V2,V3),containsMethod(V3,B),methodName(A,C2),methodName(B,C2) [0.812].
```

### 概要级解释

该规则使用 6 个背景谓词推断 `overridesMethod/2`。

### 详细级解释

- `containsMethod(V1, A)`: 一个类声明或包含某个方法。
- `containsClass(V2, V1)`: 一个包包含某个类。
- `containsClass(V2, V3)`: 一个包包含某个类。
- `containsMethod(V3, B)`: 一个类声明或包含某个方法。
- `methodName(A, C2)`: 谓词 methodName/2。
- `methodName(B, C2)`: 谓词 methodName/2。

### 示例级解释模板

若规则头中的变量被一个具体正例替换，则系统会在背景事实中寻找规则体里所有关系是否同时成立；如果全部成立，该正例被规则覆盖。

### 统计解释

该规则在当前样例上的 precision=0.846, recall=0.825, accuracy=0.892, F1=0.835。反馈标签为 `mixed_errors`。
