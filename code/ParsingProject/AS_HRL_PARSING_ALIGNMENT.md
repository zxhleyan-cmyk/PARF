# ParsingProject 与 Agent‑Symbolic Hybrid Rule Learning (AS-HRL) 目标对齐检查

## 1. 结论概览

当前 `ParsingProject` 已经具备 AS-HRL 第一阶段所需的核心解析能力：

- 可以扫描 Java 项目。
- 可以用 tree-sitter-java 提取包、类、方法、导入、继承/实现、方法调用。
- 可以写入 Neo4j 图数据库。
- 可以导出论文口径的 Popper 文件，复现 `isAllowedToUse/2` 学习任务。

因此，当前解析器适合作为 AS-HRL 的事实库构建入口。  
但它目前更偏向“论文复现”的最小元模型，距离 AS-HRL 要验证的复杂真实架构元模型还差一层导出与规范化能力。

## 2. 已支持的事实与图关系

`ParsingJavaProjects.py` 当前构建如下 Neo4j 图结构：

| Neo4j 元素 | 含义 | AS-HRL 可用谓词 |
| --- | --- | --- |
| `(:Package {name})` | Java 包 | `package/1` |
| `(:Class {fqn, simpleName})` | Java 类/接口/枚举 | `class/1` |
| `(:Method {signature, name})` | 方法 | `method/1`, `methodName/2` |
| `(Package)-[:CONTAINS_CLASS]->(Class)` | 包包含类 | `containsClass/2` |
| `(Class)-[:CONTAINS_METHOD]->(Method)` | 类包含方法 | `containsMethod/2` |
| `(Class)-[:IMPORTS]->(Class)` | 类导入类 | `importsClass/2` |
| `(Class)-[:INHERITS {type}]->(Class)` | 继承或实现 | `inheritsClass/2`, `implementsInterface/2` |
| `(Method)-[:CALLS]->(Method)` | 方法调用 | `callsMethod/2` |

这些关系覆盖了用户目标中提到的多类型元模型：类、包、方法、继承、调用等。

## 3. 与论文复现目标的符合性

`export_to_popper_paper.py` 已经与原论文的核心设置对齐：

- 目标谓词：`isAllowedToUse(package, package)`。
- 背景谓词：`package/1`、`class/1`、`containsPackage/2`、`containsClass/2`、`importsClass/2`。
- 当前复现结果已能学习到等价规则：

```prolog
isAllowedToUse(A,B) :-
    importsClass(D,C),
    containsClass(A,D),
    containsClass(B,C).
```

这说明从源码解析到 Popper 学习的最小链路是有效的。

## 4. 与 AS-HRL 目标的差距

### 4.1 Popper 导出谓词不足

Neo4j 中已经有 `CALLS`、`INHERITS`、`CONTAINS_METHOD`，但当前论文口径导出器没有把这些关系系统性写入 `bk.pl` 和 `bias.pl`。  
这会限制 AS-HRL 的复杂元模型实验，因为 Popper 实际只能看到包/类/导入关系。

### 4.2 谓词命名需要统一

当前存在两套命名风格：

- Neo4j 关系：`CONTAINS_CLASS`, `IMPORTS`, `CALLS`
- 论文/Prolog 谓词：`containsClass`, `importsClass`

建议 AS-HRL 统一使用论文风格的 Prolog 谓词名：

- `containsPackage/2`
- `containsClass/2`
- `containsMethod/2`
- `importsClass/2`
- `inheritsClass/2`
- `implementsInterface/2`
- `callsMethod/2`
- `declaresMethod/2`
- `methodInClass/2`

### 4.3 方法调用解析是近似解析

当前 `CALLS` 解析基于 tree-sitter 与局部类型解析，对 Java 动态绑定、重载、链式调用、泛型擦除和依赖注入场景只能给出近似结果。  
对于规则学习实验，这种近似是可接受的，但应在实验报告中作为内部效度威胁说明。

### 4.4 缺少事实质量标注

噪声实验需要区分三类事实：

- 训练标签事实：`pos/1`, `neg/1`
- 结构背景事实：`containsClass/2`, `importsClass/2`, `callsMethod/2`
- 无关干扰事实：与目标谓词无关的额外谓词

当前导出器没有记录事实来源、事实类别和可删除性。后续应在 `stats.json` 或单独 metadata 文件中记录这些信息。

## 5. 建议方案

### 阶段 A: 保持论文复现链路稳定

继续保留 `export_to_popper_paper.py` 作为论文对齐导出器，不在其中加入复杂功能，避免破坏复现结果。

### 阶段 B: 新增 AS-HRL 通用导出器

建议新增 `export_to_nshrl.py`，面向复杂元模型导出：

```prolog
package(pkg).
class(cls).
method(m).
containsClass(pkg, cls).
containsMethod(cls, m).
importsClass(cls1, cls2).
inheritsClass(cls1, cls2).
implementsInterface(cls1, cls2).
callsMethod(m1, m2).
methodInClass(m, cls).
```

同时生成：

- `bk.pl`
- `exs.pl`
- `bias_full.pl`
- `predicates.json`
- `metadata.json`

其中 `predicates.json` 描述每个谓词的参数类型、来源关系和是否适合用于目标规则。

### 阶段 C: 在 Rulelearning 中做剪枝而不是在解析器中做剪枝

解析器应尽量完整导出事实；AS-HRL 的搜索空间剪枝应放在 `Rulelearning` 中完成。这样可以保持事实库可复用，并允许对同一事实库运行不同的谓词数量设置：

- 5 predicates
- 10 predicates
- 15 predicates
- 20 predicates

### 阶段 D: 为噪声注入保留原始干净事实库

建议目录结构：

```text
datasets/
  teammates_v5_110_clean/
    bk.pl
    exs.pl
    bias_full.pl
    predicates.json
  teammates_v5_110_noise_10_label_flip/
    bk.pl
    exs.pl
    bias_full.pl
    noise_report.json
```

噪声不要直接写回 Neo4j，也不要覆盖干净导出结果。

## 6. 推荐优先级

1. 使用现有 `paper_reproduction_v5_110_latest` 作为 AS-HRL 最小运行样例。
2. 在 `Rulelearning` 中完成谓词排序、bias 剪枝、Popper 调度和结果解释。
3. 新增复杂元模型导出器，把 Neo4j 中已有的 `INHERITS`、`CALLS`、`CONTAINS_METHOD` 导出到 Popper。
4. 对方法级调用和继承规则增加专门的正负例构造策略。
5. 加入噪声注入和批量实验脚本。

## 7. 可以直接研究的规则任务

### 包级允许使用规则

```prolog
isAllowedToUse(A,B) :-
    containsClass(A,C),
    containsClass(B,D),
    importsClass(C,D).
```

用途：复现论文、作为 AS-HRL baseline。

### 类级允许调用规则

```prolog
canCallClass(A,B) :-
    containsMethod(A,M1),
    containsMethod(B,M2),
    callsMethod(M1,M2).
```

用途：验证方法调用谓词是否能提升架构约束表达能力。

### 继承/实现规则

```prolog
mustImplement(A,B) :-
    containsClass(P,A),
    implementsInterface(A,B).
```

用途：验证 OOP 元模型扩展。

### 禁止跨层调用规则

```prolog
violatesLayer(A,B) :-
    layer(A,ui),
    layer(B,dao),
    containsClass(A,C),
    containsClass(B,D),
    importsClass(C,D).
```

用途：后续引入人工层级标注或从包名启发式推断层级。
