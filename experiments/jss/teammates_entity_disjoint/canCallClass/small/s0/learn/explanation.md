## 规则解释

### 逻辑规则

```prolog
canCallClass(A,B) :- containsClass(V1,A),containsClass(V1,V2),importsClass(V3,V2),importsClass(V3,B) [0.787].
```

### 概要级解释

该规则使用 4 个背景谓词推断 `canCallClass/2`。

### 详细级解释

- `containsClass(V1, A)`: 一个包包含某个类。
- `containsClass(V1, V2)`: 一个包包含某个类。
- `importsClass(V3, V2)`: 一个类导入另一个类。
- `importsClass(V3, B)`: 一个类导入另一个类。

### 示例级解释模板

若规则头中的变量被一个具体正例替换，则系统会在背景事实中寻找规则体里所有关系是否同时成立；如果全部成立，该正例被规则覆盖。

### 统计解释

该规则在当前样例上的 precision=0.712, recall=0.925, accuracy=0.850, F1=0.804。反馈标签为 `mixed_errors`。
