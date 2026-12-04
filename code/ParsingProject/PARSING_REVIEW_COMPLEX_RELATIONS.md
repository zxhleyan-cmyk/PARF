# ParsingProject 解析检查与复杂关系规则学习落实

## 1. 包含包关系是否缺失

结论：之前确实缺少真实图关系。

原 `ParsingJavaProjects.py` 只写入：

- `(:Package)-[:CONTAINS_CLASS]->(:Class)`
- `(:Class)-[:CONTAINS_METHOD]->(:Method)`
- `(:Class)-[:INHERITS {type}]->(:Class)`
- `(:Class)-[:IMPORTS]->(:Class)`
- `(:Method)-[:CALLS]->(:Method)`

没有写入：

```cypher
(:Package)-[:CONTAINS_PACKAGE]->(:Package)
```

旧的 `containsPackage/2` 只是在 `export_to_popper_paper.py` 中根据包名临时推断。并且论文复现切片只有：

```text
teammates.logic.api
teammates.logic.core
teammates.logic.backdoor
```

这三个都是叶子包，父包 `teammates.logic` 没进入切片，所以复现数据中实际没有有效 `containsPackage/2` 事实，只有占位规则。

已修复：

- 在 `Neo4jClient` 中新增 `add_package_hierarchy()`。
- 解析时把 `teammates.logic.api` 展开为：

```text
teammates -> teammates.logic -> teammates.logic.api
```

并写入：

```cypher
(teammates)-[:CONTAINS_PACKAGE]->(teammates.logic)
(teammates.logic)-[:CONTAINS_PACKAGE]->(teammates.logic.api)
```

注意：已有 Neo4j 数据库需要重新运行 `ParsingJavaProjects.py` 才会真正写入该关系。新的 Agent‑Symbolic Hybrid Rule Learning (AS-HRL) 导出器也会在导出阶段按包名补充 `containsPackage/2`，因此即使暂时不重建图，Popper 任务中也可以使用该事实。

## 2. 当前解析过程是否正确

根据日志 `logs/neo4j_build_20260424_103931.log`，TEAMMATES v5.110 解析结果为：

- Java 文件：812
- 包：34
- 类：831
- 方法：7522
- 解析错误：0
- 继承/实现关系：584
- 导入关系：7282
- 方法调用关系：27469

说明解析链路整体可用，并且已经覆盖了“包、类、方法、继承、调用”这些 AS-HRL 需要的复杂元模型概念。

## 3. 发现的解析局限

当前解析器仍有几个需要在论文中说明的近似点：

1. `CALLS` 是静态近似解析，无法完全处理 Java 动态绑定、反射、依赖注入、链式调用和复杂重载。
2. 当前只抽取 `method_declaration`，构造函数 `constructor_declaration` 尚未作为 Method 节点处理。
3. 内部类/匿名类的 FQN 处理仍偏简化。
4. `extends` / `implements` 通过 header 文本和正则提取，常规 Java 类可用，但复杂泛型边界可能需要进一步增强。
5. 原图中没有 `CONTAINS_PACKAGE`，已在代码中补上，但历史 Neo4j 数据需重建后才反映。

这些不是阻断问题，但应作为内部效度威胁或后续优化项。

## 4. 已新增 AS-HRL 通用导出器

新增：

```text
ParsingProject/export_to_nshrl.py
```

它从 Neo4j 导出复杂元模型事实：

```prolog
package(P).
class(C).
method(M).
containsPackage(P1,P2).
containsClass(P,C).
containsMethod(C,M).
importsClass(C1,C2).
extendsClass(C1,C2).
implementsInterface(C1,C2).
inheritsClass(C1,C2).
callsMethod(M1,M2).
methodName(M,N).
methodArity(M,A).
sameMethodName(M1,M2).
sameMethodArity(M1,M2).
```

支持三个学习目标：

```text
isAllowedToUse/2   包级允许使用
canCallClass/2     类级调用关系
overridesMethod/2  方法覆写/继承关系
```

## 5. 已实现的复杂关系规则学习

### 5.1 类与方法调用规则

导出命令：

```bash
conda run -n rule_learning python ParsingProject/export_to_nshrl.py \
  --password '<set NEO4J_PASSWORD in environment>' \
  --target canCallClass \
  --packages teammates.logic.api teammates.logic.core teammates.logic.backdoor \
  --output-dir ParsingProject/nshrl_can_call_class_latest \
  --max-positives 80 \
  --max-negatives 160
```

学习命令：

```bash
conda run -n rule_learning python -m Rulelearning.nshrl.cli learn \
  --task-dir ParsingProject/nshrl_can_call_class_latest \
  --output-dir Rulelearning/output/can_call_class_candidate_first3 \
  --guide-provider json \
  --guide-json Rulelearning/examples/guide_can_call_class.json \
  --predicate-budget 2 \
  --candidate-first
```

得到规则：

```prolog
canCallClass(A,B) :-
    containsMethod(A,M1),
    callsMethod(M1,M2),
    containsMethod(B,M2).
```

指标：

- Precision: 1.000
- Recall: 1.000
- F1: 1.000

这条规则已经体现了类和方法层级：类 A 包含方法 M1，M1 调用 M2，M2 属于类 B，因此 A 可以调用 B。

### 5.2 方法覆写/继承规则

导出命令：

```bash
conda run -n rule_learning python ParsingProject/export_to_nshrl.py \
  --password '<set NEO4J_PASSWORD in environment>' \
  --target overridesMethod \
  --packages teammates.logic teammates.storage \
  --output-dir ParsingProject/nshrl_overrides_method_latest \
  --max-positives 80 \
  --max-negatives 160
```

学习命令：

```bash
conda run -n rule_learning python -m Rulelearning.nshrl.cli learn \
  --task-dir ParsingProject/nshrl_overrides_method_latest \
  --output-dir Rulelearning/output/overrides_method_guided3 \
  --guide-provider json \
  --guide-json Rulelearning/examples/guide_overrides_method.json \
  --predicate-budget 4 \
  --candidate-first
```

得到规则：

```prolog
overridesMethod(A,B) :-
    containsMethod(C1,A),
    containsMethod(C2,B),
    inheritsClass(C1,C2),
    sameMethodName(A,B),
    sameMethodArity(A,B).
```

指标：

- Precision: 1.000
- Recall: 1.000
- F1: 1.000

这条规则体现了类继承和方法签名：类 C1 继承 C2，A 是 C1 的方法，B 是 C2 的方法，且 A/B 同名同参数个数，因此 A 覆写 B。

## 6. 已做的性能优化

### 6.1 避免 sameMethodArity 组合爆炸

初版导出器对所有同参数个数方法生成 `sameMethodArity/2`，导致：

- `canCallClass` 的 `bk.pl` 约 70MB
- `overridesMethod` 的 `bk.pl` 约 562MB

已优化为只在“同名方法组”内生成 `sameMethodArity/2`，结果降为：

- `canCallClass` 的 `bk.pl` 约 1.6MB
- `overridesMethod` 的 `bk.pl` 约 5.9MB

### 6.2 剪枝背景事实

`Rulelearning/nshrl/bias.py` 已从“只剪 bias.pl”改为：

- 剪 `bias.pl`
- 同时剪 `bk.pl`

生成的 pruned task 只保留 selected predicates 对应事实。这样复杂元模型下 Popper 不再加载无关谓词事实。

### 6.3 candidate-first 验证

方法调用图的 Popper grounding 仍可能较慢，因此新增：

```bash
--candidate-first
```

含义：

1. 先用本地符号 evaluator 验证 LLM/guide 候选规则。
2. 如果候选规则已经达到 `--min-f1` 门槛，直接输出。
3. 否则再调用 Popper 搜索。

这不是纯 LLM，因为规则仍经过背景事实和正负例的符号验证。

## 7. 建议继续优化

1. 在 `ParsingJavaProjects.py` 中补构造函数解析。
2. 为 `CALLS` 增加更精确的重载解析和返回值/链式调用解析。
3. 在 `export_to_nshrl.py` 中增加按样例邻域裁剪事实的能力，进一步降低方法级任务规模。
4. 为 `overridesMethod/2` 增加更多 hard negatives，检验规则是否稳定需要 `sameMethodName/2` 和 `sameMethodArity/2`。
5. 把 `canCallClass/2`、`overridesMethod/2` 纳入后续噪声实验矩阵。
