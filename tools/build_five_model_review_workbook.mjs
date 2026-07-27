import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const root = process.cwd();
const dataDir = path.join(root, "data", "reviews", "five_model_pilot");
const outputDir = path.join(root, "outputs", "five_model_review_pilot");
const readJsonl = async (name) => (await fs.readFile(path.join(dataDir, name), "utf8"))
  .split(/\r?\n/).filter(Boolean).map(JSON.parse);
const queue = await readJsonl("human_review_queue.jsonl");
const cases = Object.fromEntries((await readJsonl("pilot_subset.jsonl")).map(x => [x.case_id, x]));
const votes = await readJsonl("model_votes.jsonl");
const byCase = Object.groupBy(votes, x => x.case_id);

const wb = Workbook.create();
const guide = wb.worksheets.add("使用说明");
const r1 = wb.worksheets.add("组员1独立复核");
const r2 = wb.worksheets.add("组员2独立复核");
const summary = wb.worksheets.add("自动汇总");
const modelRef = wb.worksheets.add("五模型参考");
const labels = wb.worksheets.add("标签说明");
const types = wb.worksheets.add("诈骗类型说明");
const options = wb.worksheets.add("选项字典");
for (const s of [guide,r1,r2,summary,modelRef,labels,types,options]) s.showGridLines = false;

const navy="#16324F", blue="#DCEAF7", pale="#F3F7FA", yellow="#FFF4CC";
const fraudTypes=[
  ["impersonated_customer_service","冒充客服"],["fake_investment","虚假投资理财"],
  ["task_rebate","刷单返利"],["impersonated_acquaintance_or_leader","冒充熟人或领导"],
  ["impersonated_law_enforcement","冒充公检法"],["loan_or_credit","贷款或征信诈骗"],
  ["phishing_or_account_takeover","钓鱼或账户接管"],["ticket_game_virtual_goods","票务、游戏或虚拟商品"],
  ["romance_or_trust_fraud","情感或长期信任诈骗"],["ai_impersonation","AI换脸或拟声冒充"],
  ["other_fraud","其他诈骗"],["normal","正常"],["insufficient","信息不足"]
];
options.getRange("A1:B14").values=[["诈骗类型选项","中文解释"],...fraudTypes];
options.getRange("D1:D4").values=[["标签"],["fraud"],["normal"],["insufficient"]];
options.getRange("F1:F4").values=[["风险"],["low"],["medium"],["high"]];
options.getRange("H1:H4").values=[["证据充分性"],["sufficient"],["insufficient"],["disputed"]];
options.getRange("J1:J4").values=[["来源核验"],["verified"],["unverified"],["not_applicable"]];
options.getRange("L1:L4").values=[["最终结论"],["accept"],["revise"],["reject"]];
options.getRange("A1:L1").format={fill:navy,font:{bold:true,color:"#FFFFFF"}};

guide.getRange("A1:H2").merge();
guide.getRange("A1").values=[["青盾项目｜五模型协同标注人工复核表"]];
guide.getRange("A1:H2").format={fill:navy,font:{bold:true,color:"#FFFFFF",size:18},horizontalAlignment:"center",verticalAlignment:"center"};
guide.getRange("A4:B10").values=[
  ["需人工复核案例",queue.length],
  ["审核方式","两名组员先独立填写，不提前讨论"],
  ["第一步","分别填写“组员1独立复核”和“组员2独立复核”"],
  ["第二步","完成后查看“自动汇总”，只讨论仍有分歧的案例"],
  ["第三步","最后再查看“五模型参考”，防止被模型意见锚定"],
  ["注意","多数投票不是事实金标准；真实来源仍需链接和机构信息证明"],
  ["禁止","不要直接修改原始JSONL；由程序合并最终结论"]
];
guide.getRange("A4:A10").format={fill:blue,font:{bold:true,color:navy}};
guide.getRange("B4:B10").format={fill:pale,wrapText:true};
guide.getRange("A:A").format.columnWidth=20; guide.getRange("B:B").format.columnWidth=80;
guide.getRange("A4:B10").format.rowHeight=40;

const headers=["序号","case_id","分歧级别","路由原因","原标签","原类型","原风险","案例文本",
  "五模型候选标签","五模型候选类型","五模型候选风险",
  "final_binary_label","final_fraud_type","final_risk_level","evidence_sufficiency",
  "source_verified","reviewer_reason","final_decision","reviewer_name","review_date"];
function reviewerSheet(sheet, tableName){
  sheet.getRange("A1:T1").values=[headers];
  sheet.getRange("A1:T1").format={fill:navy,font:{bold:true,color:"#FFFFFF"},wrapText:true};
  const rows=queue.map((q,i)=>{
    const c=cases[q.case_id];
    return [i+1,q.case_id,q.agreement,(q.routing_reasons||[]).join("；"),c.binary_label,c.fraud_type,c.risk_level,c.text,
      q.binary_label,q.fraud_type,q.risk_level,"","","","","","","","",""];
  });
  if(rows.length) sheet.getRange(`A2:T${rows.length+1}`).values=rows;
  const end=Math.max(2,rows.length+1);
  sheet.getRange(`A2:K${end}`).format={fill:pale,wrapText:true,verticalAlignment:"top"};
  sheet.getRange(`L2:T${end}`).format={fill:yellow,wrapText:true,verticalAlignment:"top"};
  sheet.getRange(`L2:L${end}`).dataValidation={rule:{type:"list",formula1:"'选项字典'!$D$2:$D$4"}};
  sheet.getRange(`M2:M${end}`).dataValidation={rule:{type:"list",formula1:"'选项字典'!$A$2:$A$14"}};
  sheet.getRange(`N2:N${end}`).dataValidation={rule:{type:"list",formula1:"'选项字典'!$F$2:$F$4"}};
  sheet.getRange(`O2:O${end}`).dataValidation={rule:{type:"list",formula1:"'选项字典'!$H$2:$H$4"}};
  sheet.getRange(`P2:P${end}`).dataValidation={rule:{type:"list",formula1:"'选项字典'!$J$2:$J$4"}};
  sheet.getRange(`R2:R${end}`).dataValidation={rule:{type:"list",formula1:"'选项字典'!$L$2:$L$4"}};
  const widths=[7,14,17,36,11,28,10,70,15,28,15,18,30,16,20,16,52,16,15,15];
  widths.forEach((w,i)=>sheet.getRangeByIndexes(0,i,end,1).format.columnWidth=w);
  sheet.getRange(`A2:T${end}`).format.rowHeight=72;
  sheet.freezePanes.freezeRows(1); sheet.freezePanes.freezeColumns(2);
  if(rows.length) sheet.tables.add(`A1:T${end}`,true,tableName);
}
reviewerSheet(r1,"ReviewerOneTable"); reviewerSheet(r2,"ReviewerTwoTable");

const sumHeaders=["序号","case_id","组员1标签","组员2标签","组员1类型","组员2类型","组员1风险","组员2风险",
  "组员1结论","组员2结论","完成状态","一致性","最终标签","最终类型","最终风险","最终结论","负责人","确认日期"];
summary.getRange("A1:R1").values=[sumHeaders];
summary.getRange("A1:R1").format={fill:navy,font:{bold:true,color:"#FFFFFF"},wrapText:true};
for(let i=0;i<queue.length;i++){
  const row=i+2;
  summary.getRange(`A${row}:B${row}`).values=[[i+1,queue[i].case_id]];
  summary.getRange(`C${row}:J${row}`).formulas=[[`='组员1独立复核'!L${row}`,`='组员2独立复核'!L${row}`,
    `='组员1独立复核'!M${row}`,`='组员2独立复核'!M${row}`,`='组员1独立复核'!N${row}`,
    `='组员2独立复核'!N${row}`,`='组员1独立复核'!R${row}`,`='组员2独立复核'!R${row}`]];
  summary.getRange(`K${row}`).formulas=[[`=IF(COUNTBLANK(C${row}:J${row})>0,"待完成","已完成")`]];
  summary.getRange(`L${row}`).formulas=[[`=IF(K${row}="待完成","待完成",IF(AND(C${row}=D${row},E${row}=F${row},G${row}=H${row},I${row}=J${row}),"两人一致","仍有分歧"))`]];
}
const send=Math.max(2,queue.length+1);
summary.getRange(`M2:M${send}`).dataValidation={rule:{type:"list",formula1:"'选项字典'!$D$2:$D$4"}};
summary.getRange(`N2:N${send}`).dataValidation={rule:{type:"list",formula1:"'选项字典'!$A$2:$A$14"}};
summary.getRange(`O2:O${send}`).dataValidation={rule:{type:"list",formula1:"'选项字典'!$F$2:$F$4"}};
summary.getRange(`P2:P${send}`).dataValidation={rule:{type:"list",formula1:"'选项字典'!$L$2:$L$4"}};
summary.getRange(`M2:R${send}`).format={fill:yellow};
[7,14,14,14,28,28,12,12,14,14,13,15,15,30,13,15,15,15].forEach((w,i)=>summary.getRangeByIndexes(0,i,send,1).format.columnWidth=w);
summary.freezePanes.freezeRows(1); summary.freezePanes.freezeColumns(2);
if(queue.length) summary.tables.add(`A1:R${send}`,true,"ReviewSummaryTable");

const refHeaders=["序号","case_id","Reviewer","请求模型","返回模型","标签","类型","风险","证据充分性","置信度","理由"];
modelRef.getRange("A1:K1").values=[refHeaders]; modelRef.getRange("A1:K1").format={fill:navy,font:{bold:true,color:"#FFFFFF"}};
const refRows=[];
for(const [i,q] of queue.entries()){
  for(const v of (byCase[q.case_id]||[])){
    const p=v.parsed_response||{};
    refRows.push([i+1,q.case_id,v.reviewer_id,v.requested_model,v.returned_model,p.binary_label,p.fraud_type,p.risk_level,p.evidence_sufficiency,p.confidence,p.reason]);
  }
}
if(refRows.length) modelRef.getRange(`A2:K${refRows.length+1}`).values=refRows;
[7,14,10,24,24,12,30,11,18,10,60].forEach((w,i)=>modelRef.getRangeByIndexes(0,i,Math.max(2,refRows.length+1),1).format.columnWidth=w);
modelRef.getRange(`A2:K${Math.max(2,refRows.length+1)}`).format={wrapText:true,verticalAlignment:"top"};
modelRef.freezePanes.freezeRows(1); modelRef.freezePanes.freezeColumns(2);

labels.getRange("A1:C5").values=[
  ["标签","含义","判断原则"],["fraud","诈骗","文本有足够诈骗流程或意图证据"],
  ["normal","正常","合理业务或交流，缺少诈骗证据"],["insufficient","信息不足","不能可靠区分诈骗与正常"],
  ["重要规则","标签与类型必须一致","normal→normal；insufficient→insufficient；fraud→具体类型"]
];
labels.getRange("A1:C1").format={fill:navy,font:{bold:true,color:"#FFFFFF"}};
labels.getRange("A:C").format.columnWidth=42; labels.getRange("A1:C5").format={wrapText:true};
types.getRange("A1:C14").values=[["英文类型","中文类型","填写提示"],...fraudTypes.map(x=>[...x,"仅当标签匹配时选择"])];
types.getRange("A1:C1").format={fill:navy,font:{bold:true,color:"#FFFFFF"}};
types.getRange("A:A").format.columnWidth=36;types.getRange("B:C").format.columnWidth=28;

await fs.mkdir(outputDir,{recursive:true});
for(const [sheetName,range,fileName] of [
  ["使用说明","A1:H12","使用说明.png"],["组员1独立复核",`A1:T${Math.min(send,10)}`,"组员1.png"],
  ["组员2独立复核",`A1:T${Math.min(send,10)}`,"组员2.png"],["自动汇总",`A1:R${Math.min(send,15)}`,"自动汇总.png"],
  ["五模型参考",`A1:K${Math.min(refRows.length+1,15)}`,"五模型参考.png"],["标签说明","A1:C5","标签说明.png"],
  ["诈骗类型说明","A1:C14","诈骗类型说明.png"],["选项字典","A1:L14","选项字典.png"]
]){
  const image=await wb.render({sheetName,range,scale:1,format:"png"});
  await fs.writeFile(path.join(outputDir,fileName),new Uint8Array(await image.arrayBuffer()));
}
const inspect=await wb.inspect({kind:"table",range:`自动汇总!A1:R${Math.min(send,12)}`,include:"values,formulas",maxChars:12000});
await fs.writeFile(path.join(outputDir,"inspection.ndjson"),inspect.ndjson,"utf8");
const errors=await wb.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",options:{useRegex:true,maxResults:300}});
await fs.writeFile(path.join(outputDir,"formula_errors.ndjson"),errors.ndjson,"utf8");
const file=await SpreadsheetFile.exportXlsx(wb);
await file.save(path.join(outputDir,"青盾项目_五模型争议案例_组员双人独立复核表.xlsx"));
