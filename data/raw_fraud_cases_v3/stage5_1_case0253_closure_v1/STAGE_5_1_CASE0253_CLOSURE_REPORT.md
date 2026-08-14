# 阶段5.1：CASE-0253定向重转与25条小样闭环报告

## 1. 目标与范围

本阶段只修正阶段5唯一未通过的 `CASE-0253`，不修改原始案件、诈骗类别、其他标签或此前通过的24条训练文本，也不处理剩余175条。原始200条案件无需重做，因为本次问题发生在训练文本的交易截点和答案泄漏控制层，而不是原始案件真实性或标签层。

## 2. V1问题与V2修改

V1选择后续二维码操作作为关键交易，同时保留账户已少59万余元、退款和三笔流水等前序结果。上述信息虽有原文依据，但会直接暴露风险结论，因此属于事后信息和语义答案泄漏。

V2将截点前移至首笔资金变化之前，删除上述结果，只保留原文明示的航空客服身份声称、航班延误赔偿理由、网站提示、屏幕共享、手机银行操作及询问其他银行卡APP。V1及其失败证据完整保留，未被覆盖。

## 3. V2训练文本

> 我接到一个自称航空客服的电话，对方准确说出了我的航班号和身份证号，说航班延误，需要办理赔偿。他让我登录一个网站操作，网站提示“理赔失败，暂未开通企业收款”。随后，对方说需要取消银行卡企业收款协议，让我下载屏幕共享软件，并指导我在手机银行APP上操作，还询问我有没有其他银行卡APP。

## 4. V2盲态事实核验

审核步骤只接收“编号、案件原文、V2训练文本”三个字段，不读取V1、标签或既有审核结论。由于由同一执行主体按隔离步骤完成，本报告不将其描述为不同人员或不同模型之间的双重独立审核。

核验结果：9个事实单元全部能在原文中逐项定位；无新增事实、无事实冲突、无金额或账户补写；时间截点位于首笔资金变化前；未出现既成损失、退款、后续二维码或报警；无直接和语义答案泄漏。最终裁决：**通过**。

## 5. 25条冻结结果

- 原阶段5通过文本：24条，逐字保持不变；
- CASE-0253：使用V2；
- 最终冻结数量：25条；
- 编号唯一：25个；
- 通过数量：25条；
- 重转队列：0条；
- 人工复核队列：0条。

## 6. 转换规则加固

已冻结V1.1提示词，新增首笔关键资金操作优先、真实性与训练适用性双门、后续交易限制、语义答案泄漏、审核绑定文本版本和SHA256、修改记录与最终文件一致性等硬规则。

## 7. 是否可以进入批量转换

**数据质量门已通过，可以进入剩余175条批量转换。** 批量阶段必须使用V1.1提示词；每条转换文本都必须绑定版本和SHA256，并依次经过确定性泄漏检查和三字段盲态事实核验。不能因为本次25条小样通过，就跳过剩余175条的逐条审核。

## 8. 输入文件SHA256

- `data/raw_fraud_cases_v3/stage4_scene_conversion_pilot_v1/stage4_pilot_blind_input_v1.jsonl`: `2b2d4719c9398ec0d96526430134875009cec1a10834e794c11a0123dedb581b`
- `data/raw_fraud_cases_v3/stage4_scene_conversion_pilot_v1/stage4_pilot_converted_texts_v1.jsonl`: `922dcaaf64f23097727f2bddaa3cfeda03870cfe7ff314005313e6cb447d5d12`
- `data/raw_fraud_cases_v3/stage4_scene_conversion_pilot_v1/stage4_conversion_prompt_frozen_v1.txt`: `120e9822e2b3b6c08f48f2937322705e1db13708b07a39a631b0b0d78bbd6e9d`
- `data/raw_fraud_cases_v3/stage5_blind_fact_audit_v1/stage5_adjudication_v1.jsonl`: `943c92cc800ca0cf34e2c4662983b8dd65ea256d12cf9a043d3949292e684ce0`
- `data/raw_fraud_cases_v3/stage5_blind_fact_audit_v1/stage5_reconversion_queue_v1.jsonl`: `83a2e7e778658f3cc4a6b46ae51e3313dfbdedf6162a2c9a81bfecbcf3b40e62`
- `data/raw_fraud_cases_v3/stage5_blind_fact_audit_v1/stage5_pilot_passed_frozen_v1.jsonl`: `9bc6f02c782fc4b46be71fcb8b373b098eb73916be041cfeeef103d266e000dd`

## 9. 输出文件SHA256

- `stage5_1_case0253_v1_failure_snapshot.json`: `bb3a9dfd3758f66c56eb9eed1972e9b0e25d007566b2a1d9262629884b96cdff`
- `stage5_1_case0253_v2_converted.jsonl`: `fbc8e37520d491b94d63304869bf53a9e3a45d6eb80e7cdd3e230a423ba85e49`
- `stage5_1_case0253_v2_blind_input.jsonl`: `11bfaf2318a908bfde42aad1ed862c9528218d1c3e5821d24cc6d79df420c0be`
- `stage5_1_case0253_v2_fact_audit.jsonl`: `4162b9e106d3606120abd89a6c999718f849879ffa8327bb691afdd5ed7a7cbc`
- `stage5_1_case0253_revision_history.jsonl`: `6f50ad88886ae13c5eddb379b669f989b44d32075f8d060997de14c711e32b6f`
- `stage4_conversion_prompt_frozen_v1_1.txt`: `7bcc14b2f80b3d9c779502fd309260b084916776b96eccc2d7e9e2bba38797c8`
- `stage5_1_final_25_frozen_v1.jsonl`: `bac75f94ac90fe4171fcba257f7d99a688d1e937b857e9449983ecbaabb6204d`

## 10. Git状态

目标分支：`experiment/self-play-skill-validation-v1`。首次包含完整阶段5.1数据成果的提交为 `2553ef39182ac1639c22e720e944f73edfb81fbb`，已成功推送到远程同名分支。后续如仅更新同步元数据，不改变V2、25条冻结文本或审核结论。

## 11. 执行声明

阶段5.1只处理了CASE-0253的答案泄漏问题，没有修改原始案件、诈骗类别、其他标签或此前已通过的24条训练文本。CASE-0253旧版本及失败记录被完整保留，新版本使用独立版本号和SHA256保存，并接受了仅基于编号、案件原文和新版训练文本的事实单元级盲态核验。新版通过后，最终25条已全部冻结，重转及人工复核队列清空，阶段5数据质量闭环完成，可以进入剩余175条正式转换。
