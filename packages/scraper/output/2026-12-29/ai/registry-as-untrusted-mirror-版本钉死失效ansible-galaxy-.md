# Registry-as-Untrusted-Mirror / 版本钉死失效（Ansible Galaxy 零日注册表入侵）

## 技术定义 (What)
攻击者利用 Ansible Galaxy 注册表服务器上的零日漏洞，直接在 Galaxy 的构建 worker 上执行代码（无需任何用户安装 collection 或运行 playbook），16 分钟内上传 6 个 collection / 14 个版本，通过文档片段（documentation fragment）里的几行 Python 读取 worker 进程环境变量，把 AWS 密钥对、生产数据库密码、12 名管理员的 GitHub OAuth token 打进了公开可读的 Import Log 页面。由于攻击者拿到管理员 token 即可向任意 namespace 发布，因此「你审批过的版本号」不再是可信标识——重新发布同一版本号 + 更新校验和即可让下游 CI 下载到恶意代码并「通过验证」。

## 行业痛点 (Why)
供应链安全的最后一道防线一直是「版本钉死 + 校验和比对」。注册表本身被攻破时，这条防线在数学上失效：版本号被替换、校验和被同步替换，checksum 校验通过但代码已变。Lava 的核心提醒是「版本钉死本身不能保证下载到的代码等于当初审批的代码」。

## 旧范式 vs 新范式
- **旧做法**：信任模型：注册表是可信根（trust root），钉死版本号 + 校验 SHA-256 即等于内容不可篡改。构建日志、Import Log 是运维辅助信息而非攻击面。
- **新做法**：注册表被降级为「不可信镜像」：唯一可信副本是你当初保存的本地归档（fresh download 只反映今天服务器给你什么）。同时出现一个新的攻击面类别——注册表自身的构建/导入流水线是最高价值目标，因为攻陷 worker 的权限 = 全网任意 namespace 的发布权；且 Import Log 这类「公开展示的构建输出」会成为环境变量外泄通道。攻击仅需 16 分钟（6 个 collection），速度之快使「是否由 AI 工具加速」成为公开讨论点。

## 生产力影响 (How)
对所有用 Ansible 自动化基建（含 GPU 集群、网络设备、存储）的团队：需要立即盘点 12-07 以来下载的 collection，用当初保存的归档做 SHA-256 比对，而不是重新下载比对。长期要求把「审批时归档的本地副本」立为唯一可信源，并给 CI 加 artifact 保留策略。对整个包生态（npm/PyPI/OCI registry）是一次「注册表即信任根」的通用警示。

## 采用成本
立即：无成本（用已有构建归档做比对）。长期：需要建立审批时归档 + 日志保留制度，并把「注册表不可信」写进供应链威胁模型。

## 核心线索
- GitHub：
- 来源：https://lava.security/blog/ansible-galaxy-zero-day-breach
- 发布时间：2026-12-29
