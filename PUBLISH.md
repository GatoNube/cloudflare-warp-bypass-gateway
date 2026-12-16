# 发布到 GitHub 的详细步骤

这份文件给仓库维护者使用。发布前请先完成脱敏检查，并把 `LICENSE` 里的 `<YOUR_NAME_OR_GITHUB_USERNAME>` 换成你愿意公开的名字或 GitHub 用户名。

> **凭据安全**
>
> - 不要把 GitHub 密码、Personal Access Token、SSH 私钥、Cloudflare 令牌或认证链接发到聊天、Issue、截图和仓库里。
> - GitHub 网页登录、令牌创建和 SSH 公钥添加，都只在 GitHub 官方页面和你自己的电脑上完成。
> - 如果令牌曾经出现在聊天或截图里，立即到 GitHub 设置中撤销并重新创建。

## 0. 发布前准备

### 0.1 确定仓库名和可见性

建议仓库名：

```text
cloudflare-warp-bypass-gateway
```

可见性怎么选：

- **Public（公开）**：任何人都能看代码和文档。适合开源分享，但脱敏必须最严格。
- **Private（私有）**：只有你和受邀者能看。适合先自己检查、试用，确认后再改公开。

拿不准就先选 **Private**。以后可以在仓库设置里改成 Public；改公开前要再检查一次历史提交，因为旧提交里的敏感信息也会一起公开。

### 0.2 检查文件

仓库根目录应直接包含：

```text
README.md
PUBLISH.md
panel.py
install.sh
uninstall.sh
config.example.env
LICENSE
.gitignore
```

不要把外层压缩包、个人备份、日志、截图原图或 `config.env` 一起上传。

### 0.3 本地验证

在仓库目录执行：

```sh
python3 -m py_compile panel.py
sh -n install.sh
sh -n uninstall.sh
```

再人工搜索敏感词。至少检查：

- 自己的姓名、系统用户名、邮箱；
- Cloudflare 团队名、账号 ID、设备 ID、令牌；
- 真实局域网网段、路由器和旁路由地址；
- 真实 MAC、公网 IP、组网 IP；
- 家庭设备名、住址、城市、运营商账号；
- SSH 私钥、密码、认证链接。

可以用文本编辑器的全目录搜索。不要把真实敏感词写进一份准备提交的检查脚本里。

### 0.4 替换许可证占位符

打开 `LICENSE`，把：

```text
<YOUR_NAME_OR_GITHUB_USERNAME>
```

换成你愿意公开的名字或 GitHub 用户名。如果你不想用 MIT，先想清楚许可证再发布，不要发布后再随意假设别人没有使用过旧版本。

## 1. 在 GitHub 创建空仓库

网页上传和命令行推送都要先做这一步。

1. 登录 GitHub。
2. 点击右上角 `+`，选择 **New repository**。
3. **Owner** 选你的账号或组织。
4. **Repository name** 填 `cloudflare-warp-bypass-gateway`，或你确定的名字。
5. **Description** 可填一句脱敏简介，例如：

   ```text
   Linux Cloudflare WARP bypass gateway with automatic direct fallback and a LAN panel
   ```

6. 选择 **Private** 或 **Public**。
7. **不要勾选** Add a README file。
8. **不要添加** .gitignore 模板。
9. **不要选择** license 模板。
10. 点击 **Create repository**。

为什么要空仓库：本项目已经有 `README.md`、`.gitignore` 和 `LICENSE`。如果 GitHub 再自动生成一份，第一次推送容易出现不相关历史或文件冲突。

创建后页面会显示仓库地址。HTTPS 地址形如：

```text
https://github.com/<用户名>/cloudflare-warp-bypass-gateway.git
```

SSH 地址形如：

```text
git@github.com:<用户名>/cloudflare-warp-bypass-gateway.git
```

占位符要换成你的用户名和仓库名。

## 2. 方法 A：网页上传

适合不想装 Git、只发布一次的人。缺点是以后更新、看差异和回滚不如 Git 方便。

### 2.1 解压并确认层级

1. 把项目压缩包解压到一个干净目录。
2. 打开解压后的项目目录。
3. 确认你能直接看到 `README.md` 和 `panel.py`。
4. 如果外面还套了一层同名目录，上传时要进入最里面那层，避免 GitHub 仓库里多套一层目录。

### 2.2 上传

1. 打开刚创建的空仓库。
2. 点击 **uploading an existing file**，或 **Add file → Upload files**。
3. 把仓库根目录里的文件拖进上传区。
4. 确认 `.gitignore` 也在列表里。有些系统默认隐藏点开头文件；看不到时先在文件管理器里显示隐藏文件。
5. 再次确认没有 `config.env`、令牌、日志和压缩包。
6. 在提交说明里填：

   ```text
   Initial release: Cloudflare WARP bypass gateway
   ```

7. 选择直接提交到 `main` 分支。
8. 点击 **Commit changes**。

### 2.3 网页上传后的检查

1. 回到仓库首页，确认 README 自动显示；
2. 点开每个文件，确认中文没有乱码；
3. 确认 `LICENSE` 占位符已经替换；
4. 确认没有多套一层目录；
5. 如果漏了 `.gitignore`，用 **Add file → Create new file** 新建 `.gitignore`，再把本地内容粘贴进去。

## 3. 方法 B：Git 命令行推送

适合以后持续更新。先安装 Git，并确认：

```sh
git --version
```

### 3.1 设置提交身份

只给当前仓库设置，避免影响其他项目：

```sh
git config user.name "你的公开名字或用户名"
git config user.email "你的 GitHub 提交邮箱"
```

不想公开真实邮箱时，可以使用 GitHub 账号设置里提供的 no-reply 邮箱。不要把密码或令牌写进 `git config`。

### 3.2 初始化并检查状态

进入项目目录后执行：

```sh
git init
git status
```

仔细看 `git status`。如果出现 `config.env`、日志、令牌或备份文件，先停下处理 `.gitignore` 或移走文件，不要直接 `git add .`。

### 3.3 添加文件

可以逐个添加，最不容易误传：

```sh
git add README.md PUBLISH.md panel.py install.sh uninstall.sh config.example.env LICENSE .gitignore
git status
```

确认暂存区只有预期文件。也可以看暂存差异：

```sh
git diff --cached --stat
git diff --cached
```

第二条输出很长，但第一次发布值得扫一遍敏感信息。

### 3.4 第一次提交

```sh
git commit -m "Initial release: Cloudflare WARP bypass gateway"
```

### 3.5 确认主分支叫 main

```sh
git branch -M main
git branch
```

### 3.6 添加远程仓库

HTTPS 二选一：

```sh
git remote add origin https://github.com/<用户名>/cloudflare-warp-bypass-gateway.git
```

SSH 二选一：

```sh
git remote add origin git@github.com:<用户名>/cloudflare-warp-bypass-gateway.git
```

只执行其中一条。然后检查：

```sh
git remote -v
```

如果提示 `remote origin already exists`，先看现有地址。确实写错时再改：

```sh
git remote set-url origin <正确仓库地址>
```

### 3.7 推送

```sh
git push -u origin main
```

成功后，以后更新通常是：

```sh
git status
git add <改过的文件>
git commit -m "说明这次改了什么"
git push
```

## 4. HTTPS 令牌注意事项

GitHub HTTPS 推送通常不能用账号密码代替令牌。需要令牌时：

1. 只在 GitHub 官方设置页面创建；
2. 优先用细粒度令牌，只授权目标仓库；
3. 只给完成推送所需的最小权限；
4. 设置合理过期时间；
5. 令牌只粘贴到本机 Git 凭据提示或系统凭据管理器；
6. **不要把令牌发到聊天里**，也不要写进远程地址、脚本、README 或截图。

不要使用这种把令牌嵌进地址的做法：

```text
https://<令牌>@github.com/...
```

它容易留在终端历史、Git 配置和日志里。

如果电脑支持系统凭据管理器，优先让 Git 调用系统凭据存储。共享电脑上不要长期保存令牌。

## 5. SSH 注意事项

SSH 适合长期维护：

1. 在自己的电脑生成一对 SSH 密钥，给私钥设置口令；
2. 只把 `.pub` 结尾的**公钥**添加到 GitHub；
3. 私钥永远不上传、不发聊天、不放仓库；
4. 第一次连接时核对 GitHub 主机指纹，不要无条件接受陌生指纹；
5. 多台电脑最好各用各的密钥，丢了哪台就撤销哪把。

添加公钥后可用 GitHub 官方文档推荐的方式测试 SSH。测试输出里如果有账号名，公开截图前先遮住。

## 6. 常见推送错误

### 6.1 仓库不是空的

表现：推送被拒绝，提示远程已有提交。

原因通常是建仓库时勾选了自动 README、.gitignore 或 license。最干净的做法是确认远程没有重要内容后，重新建一个空仓库；不要一上来就强制推送覆盖不了解的远程历史。

### 6.2 身份验证失败

- HTTPS：确认用的是有效令牌，不是账号密码；确认令牌授权了目标仓库。
- SSH：确认远程地址是 SSH 格式、公钥已添加、本机用的是对应私钥。
- 不要为了排障把令牌或私钥发给任何人。

### 6.3 分支名不一致

查看：

```sh
git branch
git remote -v
```

本项目第一次发布建议统一用 `main`。

### 6.4 文件没上传

先看：

```sh
git status
git check-ignore -v config.env
```

`config.env` 被忽略是预期行为。`.gitignore` 本身应该提交；如果它没出现，确认文件真的存在且名字没有多出 `.txt`。

### 6.5 中文乱码

所有文本应保存为 UTF-8。不要用会把文件转成旧编码的编辑器另存。网页上发现乱码时，先修本地文件编码再重新提交。

## 7. 发布后检查清单

- [ ] 仓库名和简介正确，没有个人信息；
- [ ] 可见性是预期的 Private 或 Public；
- [ ] README 在首页正常显示，目录链接能跳；
- [ ] `panel.py`、`install.sh`、`uninstall.sh` 都在根目录；
- [ ] `config.example.env` 只有示例值；
- [ ] 没有 `config.env`、令牌、私钥、日志、真实截图；
- [ ] `LICENSE` 占位符已替换；
- [ ] `.gitignore` 已提交；
- [ ] 默认分支是 `main`；
- [ ] 从一个干净目录重新克隆或下载，能通过语法检查；
- [ ] README 的 Cloudflare 官方链接仍可打开；
- [ ] 如果是 Public，用未登录窗口看一遍仓库，确认公开内容符合预期；
- [ ] 如果以后从 Private 改 Public，重新检查全部提交历史，而不只看当前文件。

干净目录复查示例：

```sh
git clone https://github.com/<用户名>/cloudflare-warp-bypass-gateway.git /tmp/bypass-check
cd /tmp/bypass-check
python3 -m py_compile panel.py
sh -n install.sh
sh -n uninstall.sh
```

## 8. 以后发新版本

1. 先在测试设备验证，不要直接拿全家网关试未测试代码；
2. 更新 README 中受影响的步骤；
3. 重新做脱敏和语法检查；
4. 提交并推送；
5. 需要正式版本时，在 GitHub **Releases** 创建标签和说明；
6. 发布说明写清升级是否会断网、是否要改配置、怎样回滚；
7. 不要在 Release 附件里放本机 `config.env` 或备份。

## 9. 还差什么

仓库包本身准备好后，真正发布只差维护者自己的：

- GitHub 账号；
- 最终仓库名和可见性；
- `LICENSE` 里的公开名字或用户名；
- 本机 HTTPS 凭据或 SSH 密钥。

这些都不需要、也不应该发到聊天里。
