# GitHub 协作说明

## 添加组员

仓库页面进入 `Settings` → `Collaborators` → `Add people`，输入组员 GitHub 用户名。公开仓库任何人可查看，但只有获得写权限的人才能直接推送分支。

## 推荐分支

- `agent-dev`：Agent、知识库、自进化模块
- `frontend-dev`：页面和接口
- `data-dev`：数据整理、标注和测试

开发完成后创建 Pull Request 合并到 `main`。不要在 `main` 上同时修改同一文件。

## 提交信息示例

```text
feat: add fraud detector JSON schema
data: add labeled boundary cases
test: add replay regression cases
docs: explain skill evolution loop
fix: handle invalid model JSON output
```

