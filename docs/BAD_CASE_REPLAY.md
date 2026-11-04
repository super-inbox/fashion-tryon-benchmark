# Fashion try-on bad cases：离线回放

2026-11-04：已实现第一版，含 **2 个项目、13 个历史输出、29 个带 SHA-256 的关联文件**。这是历史产物与请求的离线回放，不是离线模型推理，也不是自动视觉验收。

## 运行

初次获取仓库需要 Git LFS；把资产下载到本地以后，下面的命令仅依赖 Python 3.9+ 标准库，不需要 API key、网络、GPU 或第三方 Python 包。

```sh
git lfs pull
python3 scripts/replay_badcases.py list
python3 scripts/replay_badcases.py verify
python3 scripts/replay_badcases.py replay --out outputs/badcase-replay-20261104
# 浏览器打开 outputs/badcase-replay-20261104/index.html
```

单案例：

```sh
python3 scripts/replay_badcases.py replay --case kidswear-20261015 --out outputs/kidswear-replay
python3 scripts/replay_badcases.py verify --root outputs/kidswear-replay
python3 -m unittest discover -s tests -v
```

每次选择一个**尚不存在**的输出目录，避免覆盖前次回放或人工记录。命令在写出前检查缺失文件、LFS 指针、SHA-256、路径边界和修订依赖；错误返回非零退出码。

## 回放得到什么

- `index.html`：每一步按顺序展示当时输入、输出、历史失败原因、判定来源、证据链接和原始提示词；点击图片查看原始分辨率。页面与图片完全本地化，无 CDN/API 请求。
- `requests.json`：可携带的历史请求描述，含有序输入及哈希、prompt、parent IDs、已知参数和缺失项。它是后续生成器适配的输入材料，不是可直接调用某一模型的 API 请求。
- `badcases/catalog.json` 及所需文件：自包含快照，可复制整个回放目录给他人离线查看，也可再次验证。
- `replay-result.json`：产物完整性结果；明确记录 `inference_performed: false` 和 `visual_acceptance: not_reassessed`。不会把历史 QA 的通过、修复或版本号自动升级为本次验收通过。

相同目录内容产生相同输出文件字节；这是**产物回放的确定性**，不代表生成模型能够逐像素复现历史图。

## 已纳入的真实中间结果

| Case ID | 记录范围 | 失败证据与限制 |
| --- | --- | --- |
| `cardigan-20260828` | swap-01 至 swap-06，共 6 张独立 take | 01 内搭外露；01–03 的下摆尖角搭位未还原；04–06 是结构修正候选。人物姿势参考不同，因此不伪造为逐像素父子编辑链；06 发型一致性等限制仍见原始记录。未获得客户验收。 |
| `kidswear-20261015` | front-v1→v2→v3→v4，back-v1→v2→v3，共 7 张 | 保留初次 QA 后被撤回的结论、参考图复核及后续迭代。包括肩带合并、颜色漂移、印花简化、背部红纹过度弯曲、纹理漂移与肩带过宽。back-v1 也使用 front-v1 作为配套参考，已明确记录该依赖。 |

童装数据来自 **10 月 15 日 built-in image_gen** 的过程记录，不是 11 月 1 日汇总报告中提到的 **10 月 23 日 ComfyUI** 批次；两者没有混并。v4/back-v3 仍是存在未解决问题的候选，后续 v5+ 不在这一版导入范围内。

生成图不是原始 brief。回放时使用上一步输出，仅为还原历史修改请求，不改变原始首轮 benchmark 禁止使用历史生成结果作参考的规则。所有失败判断保留原归属（operator、internal authoring、assistant visual QA），不冒充客户意见或独立校准结果。

## 现有实现盘点

- 本仓库原有 `scripts/verify_inputs.py` 只能校验首轮输入，原先没有坏例中间产物、修订链或回放入口。该校验器和原输入保持不变。
- `curify-studio/dev/jayw/design-agent-v0/tools/model-swap/model_swap.py` 已有生成脚本（本次审阅版本对应文件最近提交 `951a2f53e2a55caeed17cb9705c6475538741ed8`）：调用 Google Gemini API，支持 prompt-only、多参考、编号扩展及输出 manifest。它**不是离线推理**。默认模型名不是历史执行证明；旧 manifest 没有足够信息确认每次实际模型、seed 或完整参数。
- 开衫归档位于 `curify-gtm/client_VC_portfolio/fashion-model-08-28/`，对应原项目结构化记录。目录中的共享 prompt 已反映后期修改，不能冒充前三次执行时的精确 prompt；因此 catalog 中这些值保留 `null`。
- 童装归档位于 `agentic-adhoc/design-agent-v0/eval/real-projects/projects/2026-10-15-kidswear-mannequin-outfit-swap/`。QA JSON 保存了逐次提示词和引用顺序，但没有实际模型版本、seed 或全量运行参数。
- 没有在上述仓库/本地归档找到可对应这些输出、可直接执行的完整 ComfyUI workflow、固定权重和运行环境，因此未声称支持离线重生图。

## 来源与 schema

[数据清单](../badcases/catalog.json) 是运行入口。每个资产有路径、字节数、SHA-256、来源；图片附实际像素尺寸。新增输出与已有 brief 均按哈希关联。三份童装 QA JSON 只将历史绝对路径转为便携的资产路径，其原始 SHA-256 与转换说明记在清单中；提示词和判定文字不改写。原图字节保持不变。来源是本地历史文件快照，不能用仓库 HEAD 假定它们原先已被 Git 跟踪。

新增案例时：

1. 将原始中间输出、QA 证据放在 `badcases/<case>/`；已有 brief 引用 `projects/`，不重复篡改。
2. 在 `assets` 注册所有用到的文件及哈希；在 `cases` 中登记 brief、references 和按依赖排序的 runs。
3. 每个 run 必须有 `id`、`parent_ids`、`output`、有序 `inputs`、`prompt`、`engine`、`model`、`seed`、`parameters`、`status`、`reason`、`judged_by`、`evidence` 和 `unknowns`。未知值使用 `null`/空参数并解释，禁止拿默认值补历史参数。父节点输出必须是该 run 的输入；独立 take 不建立虚假父子链。
4. 状态为 `rejected`、`rejected_on_rereview`、`known_defect`、`unresolved_candidate`、`corrected_candidate` 之一；修复候选不等于验收通过。
5. 运行 verify、离线 replay 和测试，人工核对引用与历史判定后提交。图像沿用 Git LFS。

## 已完成与剩余边界

本次待办已完成：现有代码盘点、真实 bad case 中间数据导入、关联输入与失败证据、可执行离线产物回放、使用文档和回归测试。没有向提问方发送消息。

可转述给对方：**已有离线坏例回放代码，可查看并校验历史输入、提示词、中间输出、修订依赖和 QA；首批含开衫与童装两个项目。当前支持历史产物回放，尚不支持离线重跑生成模型。**

后续若要求重新生成，需另行补齐每次运行的精确模型/权重或 API 版本、环境、完整 workflow/参数及授权，接入对应生成器，再记录新运行与旧输出的对比；不能用现有记录保证逐像素复现。其余六个 benchmark 项目及 10 月 23–28 日批次尚未纳入本版坏例库。
