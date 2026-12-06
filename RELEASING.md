# 发布流程 / Releasing

## 复核候选版本

在干净的发布分支上执行以下命令。行为变更另外运行相关实机用例，并记录宿主、输入和候选包哈希。公开仓库使用合成用例；将原始会话和本机日志保存在工作区之外。

```sh
python3 -m unittest discover -s tests -q
python3 scripts/validate_repository.py
python3 evals/toolkit/run_integration.py --output /tmp/interview-toolkit-integration.json
```

## 构建交付包

```sh
version=5.1.0-alpha.1
output_dir="dist/$version"
python3 scripts/build_release.py --version "$version" --output-dir "$output_dir"
for module in experience direction resume preparation practice review offer; do
  python3 scripts/build_release.py --version "$version" --module "$module" --output-dir "$output_dir"
done
(cd "$output_dir" && shasum -a 256 interview-*.zip > SHA256SUMS && shasum -a 256 -c SHA256SUMS)
```

用另一个输出目录重复构建，核对八个 ZIP 的哈希和运行入口。文档或元数据变化也以准备上传的最终包为准。

## 发布与复核

1. 在 PR 中关联面向用户的[变更记录](CHANGELOG.md)、[验收记录](evals/toolkit/iteration-acceptance.md)与迁移说明。确认 GitHub Actions 检查通过，再合并。
2. 从合并后的提交创建 GitHub Release。上传八个 ZIP 和 `SHA256SUMS`。alpha、beta 和 rc 标记为 **Pre-release**。正式版本按本次发布目标标为 Latest。版本说明包含升级方法和宿主验证范围。
3. 打开 GitHub 的 Releases 页面，核对标签、发布类型和九个附件。从公开页面下载附件并校验哈希。检查中英文首页的版本链接。
