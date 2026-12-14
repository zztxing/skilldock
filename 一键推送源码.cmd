@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo  SkillDock 源码推送到 GitHub
echo  仓库: https://github.com/zztxing/skilldock
echo ============================================================
echo.
echo [前置] 请确认已在 GitHub 网页建好公开空仓库 skilldock
echo        并检查是否已安装 GitHub 凭据（首次推送会弹登录窗口）
echo.
pause

git remote remove origin 2>nul
git remote add origin https://github.com/zztxing/skilldock.git
echo 正在推送源码...
git branch -M main
git push -u origin main
if %errorlevel%==0 goto pushed

echo [提示] 远端已有初始提交（例如创建时勾选了 Add README），
echo         将用本地完整源码覆盖（新仓库无其他内容，安全）。
git push -u origin main --force

:pushed
echo.
if %errorlevel%==0 (
  echo [成功] 源码已推送到 https://github.com/zztxing/skilldock
  echo 下一步：到仓库 Releases 页面上传 3 个安装包 exe
) else (
  echo [失败] 推送未成功，多半是 GitHub 未登录。
  echo         解法一：安装 GitHub Desktop 并登录（会自动配置凭据）
  echo         解法二：生成 Personal Access Token 后重新运行本脚本，
  echo                 当提示输入用户名/密码时，用户名填 zztxing，
  echo                 密码粘贴 Token（勾选 repo 权限）。
)
pause
