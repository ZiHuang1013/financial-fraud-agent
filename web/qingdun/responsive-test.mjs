import fs from "node:fs";

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

const css = fs.readFileSync(new URL("./styles.css", import.meta.url), "utf8");
const html = fs.readFileSync(new URL("./index.html", import.meta.url), "utf8");
const app = fs.readFileSync(new URL("./app.js", import.meta.url), "utf8");

assert(css.includes("@media (max-width: 1100px)"), "缺少平板横屏断点");
assert(css.includes("@media (max-width: 900px)"), "缺少平板竖屏断点");
assert(css.includes("@media (max-width: 640px)"), "缺少手机断点");
assert(css.includes("position: fixed") && css.includes("env(safe-area-inset-bottom)"), "手机底部导航未适配安全区域");
assert(css.includes("position: sticky") && css.includes("backdrop-filter"), "平板吸顶导航未配置");
assert(css.includes("content: attr(data-label)"), "移动端风险流水缺少字段标签");
assert(css.includes("@media (hover: none) and (pointer: coarse)"), "缺少触控设备交互规则");
assert(html.includes('name="viewport"'), "缺少移动端 viewport 配置");
assert(html.includes('id="consistency-grid"') && html.includes('id="emergency-assist"'), "新增核验与止付模块未进入页面结构");
assert(css.includes(".wakeup-item") && css.includes(".emergency-step"), "新增核验与止付模块缺少响应式样式");
assert(app.includes('data-label="风险等级"') && app.includes('data-label="处置结果"'), "风险流水缺少移动端数据标签");

let braces = 0;
for (const character of css) {
  if (character === "{") braces += 1;
  if (character === "}") braces -= 1;
  assert(braces >= 0, "CSS 大括号顺序错误");
}
assert(braces === 0, "CSS 大括号未闭合");

console.log("Responsive checks passed: desktop, tablet landscape, tablet portrait, mobile.");
