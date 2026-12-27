# 图形自动点击器：GitHub 云端编译包

此项目用于在 GitHub Actions 的 Windows 云端环境编译独立 EXE。
你自己的电脑不需要安装 Python 或开发工具。

## 你需要做的事（一次性）
1. 登录 GitHub，打开 https://github.com/new
2. Repository name 填：`image-auto-clicker`
3. 选择 Public 或 Private 均可；勾选 Add a README file，然后 Create repository。
4. 在仓库页面点击 Add file -> Upload files。
5. 把本压缩包解压后，进入文件夹，将其中所有内容（包括 `.github` 隐藏文件夹）上传到仓库根目录，点击 Commit changes。
6. 打开仓库顶部的 Actions，选择 `Build Windows EXE`，点击 Run workflow（如果上传到 main 后已自动运行，可直接打开最新运行记录）。
7. 等待运行成功，在运行记录页面底部 Artifacts 下载 `图形自动点击器-Windows-x64`。
8. 解压下载的 Artifact，即可得到 `图形自动点击器.exe`。

## 注意
- GitHub 账号需要能使用 GitHub Actions；公开仓库通常可直接使用公共额度，私有仓库受账号额度限制。
- 第一次上传项目后，工作流也会自动触发；不必重复运行。
- EXE 是 Windows x64 单文件程序。首次启动可能被 Windows SmartScreen 提示“未知发布者”，这是未签名个人程序的常见提示。
- 目前程序会把三张用户提供的图片作为初始模板。程序运行时可添加更多模板。
- 首次请将循环次数设为 1，确认页面流程正确再增加次数。
