# Build script for SREv4 Admin Manual
import os

base = r'C:\Users\steven\Downloads\SREv4\docs'
out = os.path.join(base, 'admin.html')

css = '''
<style>
:root{--bg:#0f1117;--sb:#1a1d27;--bg2:#242833;--card:#1e2230;--brd:#2d3348;--tp:#e4e6f0;--ts:#9ca3b8;--tm:#6b7394;--ab:#3b82f6;--ac:#06b6d4;--ag:#10b981;--ao:#f59e0b;--ar:#ef4444;--ap:#8b5cf6;--cb:#151722}
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth;font-size:16px}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;background:var(--bg);color:var(--tp);line-height:1.7;display:flex;min-height:100vh}
.sb{width:280px;min-width:280px;background:var(--sb);color:var(--ts);position:fixed;top:0;left:0;bottom:0;overflow-y:auto;z-index:100;border-right:1px solid var(--brd)}
.sb-hdr{padding:24px 20px 16px;border-bottom:1px solid var(--brd)}
.sb-lg{display:flex;align-items:center;gap:12px}
.sb-ico{width:36px;height:36px;background:linear-gradient(135deg,var(--ac),var(--ab));border-radius:8px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:14px;color:#fff}
.sb-txt{font-size:15px;font-weight:600;color:#fff}
.sb-ver{font-size:11px;color:var(--ac);margin-top:2px;letter-spacing:.5px}
.sb-sec{padding:16px 12px 8px;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:1px;color:var(--tm)}
.sb-nav{padding:0 8px}
.sb-nav a{display:flex;align-items:center;gap:10px;padding:8px 12px;border-radius:4px;color:var(--ts);text-decoration:none;font-size:13.5px;transition:all .15s;margin-bottom:1px}
.sb-nav a:hover{background:var(--bg2);color:#fff}
.main{margin-left:280px;flex:1;min-width:0}
.ct{max-width:960px;margin:0 auto;padding:48px 40px 80px}
.ph{margin-bottom:48px;padding-bottom:24px;border-bottom:1px solid var(--brd)}
.pt{font-size:32px;font-weight:700;color:var(--tp);margin-bottom:8px;background:linear-gradient(135deg,var(--ac),var(--ab));-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}
.ps{font-size:16px;color:var(--ts)}
.badge{display:inline-block;padding:2px 10px;border-radius:12px;font-size:12px;font-weight:500;background:rgba(6,182,212,.15);color:var(--ac);border:1px solid rgba(6,182,212,.3);margin-right:6px}
h1{font-size:26px;font-weight:700;margin:48px 0 16px;padding-bottom:12px;border-bottom:2px solid var(--brd);color:var(--tp);scroll-margin-top:20px}
h2{font-size:20px;font-weight:600;margin:40px 0 14px;color:var(--ac);scroll-margin-top:20px}
h3{font-size:17px;font-weight:600;margin:32px 0 12px;color:var(--tp)}
h4{font-size:14.5px;font-weight:600;margin:24px 0 10px;color:var(--tp)}
p{margin-bottom:14px;color:var(--ts)}
strong{color:var(--tp);font-weight:600}
ul,ol{padding-left:20px;margin-bottom:14px;color:var(--ts)}
li{margin-bottom:4px}
.tag-list{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
.tag{background:var(--bg2);border:1px solid var(--brd);padding:4px 12px;border-radius:16px;font-size:12px;color:var(--ts)}
.tw{overflow-x:auto;margin:16px 0 24px;border-radius:8px;border:1px solid var(--brd)}
table{width:100%;border-collapse:collapse;font-size:13.5px}
thead{background:var(--bg2)}
th{padding:12px 16px;text-align:left;font-weight:600;color:var(--tp);border-bottom:2px solid var(--brd);white-space:nowrap}
td{padding:10px 16px;border-bottom:1px solid var(--brd);color:var(--ts)}
tr:hover td{background:rgba(59,130,246,.04)}
.cb{margin:16px 0;border-radius:8px;overflow:hidden;border:1px solid var(--cborder,#2d3348)}
.ch{display:flex;align-items:center;justify-content:space-between;padding:8px 16px;background:var(--bg2);border-bottom:1px solid #2d3348}
.cl2{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.5px;color:var(--ac)}
pre{background:var(--cb);padding:20px;overflow-x:auto;font-family:'JetBrains Mono','Fira Code','SF Mono',Consolas,monospace;font-size:13px;line-height:1.6;margin:0}
code{font-family:'JetBrains Mono','Fira Code','SF Mono',Consolas,monospace}
p code,li code,td code{background:var(--bg2);padding:2px 6px;border-radius:4px;font-size:13px;color:var(--ac);border:1px solid var(--brd)}
.kw{color:#c792ea}.st{color:#c3e88d}.cm{color:#546e7a;font-style:italic}.fn{color:#82aaff}.nu{color:#f78c6c}.va{color:#f07178}.cl{color:#ffcb6b}
.dg{background:var(--card);border:1px solid var(--brd);border-radius:12px;padding:32px;margin:24px 0;overflow-x:auto}
.dt{font-size:13px;font-weight:600;color:var(--tm);text-transform:uppercase;letter-spacing:1px;margin-bottom:20px}
.ag{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;min-width:600px}
.ab{background:var(--bg2);border:1px solid var(--brd);border-radius:8px;padding:16px;text-align:center;transition:all .2s}
.ab:hover{border-color:var(--ab);box-shadow:0 0 20px rgba(59,130,246,.1)}
.ab .ico{font-size:28px;margin-bottom:8px}.ab .lb{font-size:13px;font-weight:600;color:var(--tp)}.ab .ds{font-size:11px;color:var(--tm);margin-top:4px}
.ab.acy{border-color:var(--ac);background:rgba(6,182,212,.06)}
.ab.agn{border-color:var(--ag);background:rgba(16,185,129,.06)}
.ab.apu{border-color:var(--ap);background:rgba(139,92,246,.06)}
.ab.aor{border-color:var(--ao);background:rgba(245,158,11,.06)}
.flow{display:flex;align-items:center;gap:0;min-width:700px}
.fi{flex:1;background:var(--bg2);border:1px solid var(--brd);border-radius:8px;padding:14px 12px;text-align:center}
.fi .fl{font-size:12px;font-weight:600;color:var(--ac)}.fi .fd{font-size:11px;color:var(--tm);margin-top:2px}
.fa{padding:0 8px;color:var(--ab);font-size:20px;font-weight:bold}
.er{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;min-width:600px}
.et{background:var(--bg2);border:1px solid var(--brd);border-radius:8px;overflow:hidden}
.en{background:rgba(59,130,246,.15);padding:8px 14px;font-size:12px;font-weight:700;color:var(--ab);border-bottom:1px solid var(--brd)}
.ef{padding:5px 14px;font-size:12px;border-bottom:1px solid rgba(45,51,72,.5);display:flex;align-items:center;gap:6px}
.ef:last-child{border-bottom:none}
.ef .ky{font-size:10px;padding:1px 5px;border-radius:3px;font-weight:600}
.k-pk{background:rgba(245,158,11,.2);color:var(--ao)}.k-fk{background:rgba(139,92,246,.2);color:var(--ap)}.k-nn{background:rgba(239,68,68,.2);color:var(--ar)}
.ef .fn{color:var(--tp);font-family:monospace}.ef .ft2{color:var(--tm);margin-left:auto;font-size:11px}
.cg{display:grid;grid-template-columns:repeat(2,1fr);gap:16px;margin:16px 0}
.card{background:var(--card);border:1px solid var(--brd);border-radius:8px;padding:20px;transition:all .2s}
.card:hover{border-color:var(--ab)}
.cti{font-size:14px;font-weight:600;color:var(--tp);margin-bottom:8px}
.cbdy{font-size:13px;color:var(--ts)}
.st{display:inline-block;padding:2px 8px;border-radius:10px;font-size:11px;font-weight:600}
.st-ok{background:rgba(16,185,129,.15);color:var(--ag)}.st-dev{background:rgba(245,158,11,.15);color:var(--ao)}.st-par{background:rgba(59,130,246,.15);color:var(--ab)}
.co{border-radius:8px;padding:16px 20px;margin:16px 0;border-left:4px solid;font-size:13.5px}
.co .ct{font-weight:700;margin-bottom:6px;font-size:13px;text-transform:uppercase;letter-spacing:.5px}
.ci2{background:rgba(59,130,246,.08);border-color:var(--ab)}.ci2 .ct{color:var(--ab)}
.cw{background:rgba(245,158,11,.08);border-color:var(--ao)}.cw .ct{color:var(--ao)}
.cd{background:rgba(239,68,68,.08);border-color:var(--ar)}.cd .ct{color:var(--ar)}
.cg2{background:rgba(16,185,129,.08);border-color:var(--ag)}.cg2 .ct{color:var(--ag)}
.steps{counter-reset:step;margin:16px 0}
.step{position:relative;padding-left:48px;padding-bottom:24px;border-left:2px solid var(--brd);margin-left:16px}
.step:last-child{border-left-color:transparent;padding-bottom:0}
.step::before{counter-increment:step;content:counter(step);position:absolute;left:-15px;top:0;width:28px;height:28px;background:var(--ab);color:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700}
.stp-t{font-size:14px;font-weight:600;color:var(--tp);margin-bottom:6px}.stp-c{font-size:13px;color:var(--ts)}
.ftree{font-family:'JetBrains Mono','Fira Code',monospace;font-size:13px;line-height:1.8;background:var(--cb);border:1px solid #2d3348;border-radius:8px;padding:20px;margin:16px 0;overflow-x:auto}
.ftree .fd{color:var(--ab);font-weight:600}.ftree .fl{color:var(--ts)}.ftree .cm{color:var(--tm);font-style:italic}
.mt{display:none;position:fixed;top:16px;left:16px;z-index:200;background:var(--sb);border:1px solid var(--brd);color:var(--tp);padding:8px 12px;border-radius:6px;cursor:pointer;font-size:18px}
@media print{.sb{display:none}.main{margin-left:0}.ct{max-width:100%;padding:24px}.mt{display:none}body{background:#fff;color:#1a1a1a}pre{background:#f5f5f5;border:1px solid #ddd}}
@media(max-width:1024px){.sb{transform:translateX(-100%)}.sb.open{transform:translateX(0)}.main{margin-left:0}.ct{padding:24px;padding-top:56px}.mt{display:block}.ag{grid-template-columns:repeat(2,1fr)}.er{grid-template-columns:repeat(2,1fr)}.cg{grid-template-columns:1fr}}
@media(max-width:640px){.ct{padding:16px;padding-top:56px}.pt{font-size:24px}h1{font-size:22px}.ag{grid-template-columns:1fr}.er{grid-template-columns:1fr}.flow{flex-direction:column;min-width:auto}.fa{transform:rotate(90deg);padding:4px 0}}
</style>
'''

with open(out, 'w', encoding='utf-8') as f:
    f.write('<!DOCTYPE html>\n<html lang="zh-CN"><head><meta charset="UTF-8">\n')
    f.write('<meta name="viewport" content="width=device-width, initial-scale=1.0">\n')
    f.write('<title>SREv4 系统管理手册</title>\n')
    f.write(css)
    f.write('</head><body>\n')
    f.write('<button class="mt" onclick="document.querySelector(\'.sb\').classList.toggle(\'open\')">&#9776;</button>\n')
    f.write('<nav class="sb">\n')
    f.write('<div class="sb-hdr"><div class="sb-lg"><div class="sb-ico">S4</div><div><div class="sb-txt">SREv4</div><div class="sb-ver">管理手册 v1.0</div></div></div></div>\n')
    f.write('<div class="sb-sec">目录</div>\n')
    f.write('<div class="sb-nav">\n')
    for href, label in [
        ('#a1','1. 系统架构'),('#a2','2. 安装与部署'),('#a21','2.1 开发环境'),('#a22','2.2 生产环境'),('#a23','2.3 系统要求'),
        ('#a3','3. 数据库管理'),('#a31','3.1 数据模型'),('#a32','3.2 数据库迁移'),('#a33','3.3 备份恢复'),
        ('#a4','4. RBAC权限'),('#a41','4.1 角色定义'),('#a42','4.2 权限矩阵'),('#a43','4.3 用户管理'),
        ('#a5','5. 适配器框架'),('#a51','5.1 适配器架构'),('#a52','5.2 支持矩阵'),('#a53','5.3 添加适配器'),
        ('#a6','6. 安全配置'),('#a61','6.1 凭据加密'),('#a62','6.2 环境变量'),
        ('#a7','7. 监控告警'),('#a71','7.1 健康检查'),('#a72','7.2 日志管理'),
        ('#a8','8. 故障排除'),('#a81','8.1 常见问题'),('#a82','8.2 调试模式'),
        ('#a9','9. API参考'),('#a91','9.1 认证'),('#a92','9.2 核心端点'),
        ('#a10','10. 开发指南'),('#a101','10.1 项目结构'),('#a102','10.2 添加功能'),('#a103','10.3 测试')
    ]:
        f.write(f'<a href="{href}">{label}</a>\n')
    f.write('</div></nav>\n')
    f.write('<div class="main"><div class="ct">\n')
    f.write('<div class="ph"><div class="pt">SREv4 系统管理手册</div>\n')
    f.write('<div class="ps">多平台 SRE 管理系统 — 完整部署、配置与开发指南</div>\n')
    f.write('<div style="margin-top:12px"><span class="badge">v1.0</span><span class="badge" style="background:rgba(16,185,129,.15);color:var(--ag);border-color:rgba(16,185,129,.3)">最新</span></div></div>\n')

    # 1. Architecture
    f.write('<h1 id="a1">1. 系统架构</h1>\n')
    f.write('<h2>1.1 技术栈</h2>\n')
    f.write('<div class="tw"><table><thead><tr><th>层级</th><th>技术</th><th>版本</th><th>说明</th></tr></thead><tbody>\n')
    for r in [('后端框架','FastAPI','0.110+','异步Web框架'),('ORM','SQLAlchemy','2.0+','异步ORM'),('数据库','SQLite/PostgreSQL','—','开发/生产'),('迁移','Alembic','1.13+','数据库版本控制'),('前端框架','React','18+','UI组件库'),('构建工具','Vite','5+','极速构建'),('语言','TypeScript','5+','类型安全'),('样式','Tailwind CSS','3+','原子化CSS'),('认证','python-jose','—','JWT认证'),('加密','cryptography','—','AES-256加密'),('日志','structlog','—','结构化日志'),('服务器','Uvicorn','—','ASGI服务器')]:
        f.write(f'<tr><td>{r[0]}</td><td><strong>{r[1]}</strong></td><td>{r[2]}</td><td>{r[3]}</td></tr>\n')
    f.write('</tbody></table></div>\n')

    f.write('<h2>1.2 系统组件图</h2>\n')
    f.write('<div class="dg"><div class="dt">系统组件架构</div><div class="ag">\n')
    f.write('<div class="ab acy"><div class="ico">&#128187;</div><div class="lb">前端层</div><div class="ds">React 18 + Vite 5<br>Tailwind CSS</div></div>\n')
    f.write('<div class="ab agn"><div class="ico">&#9881;&#65039;</div><div class="lb">API 网关</div><div class="ds">FastAPI + Uvicorn<br>路由 / 中间件</div></div>\n')
    f.write('<div class="ab apu"><div class="ico">&#128421;&#65039;</div><div class="lb">服务层</div><div class="ds">Services V2<br>业务逻辑</div></div>\n')
    f.write('<div class="ab aor"><div class="ico">&#128268;</div><div class="lb">适配器框架</div><div class="ds">AdapterFactory<br>归一化接口</div></div>\n')
    f.write('</div></div>\n')

    f.write('<h2>1.3 数据流图</h2>\n')
    f.write('<div class="dg"><div class="dt">请求数据流</div><div class="flow">\n')
    for label, desc in [('用户请求','HTTP/WebSocket'),('Nginx','反向代理/SSL'),('FastAPI','认证/路由'),('Service 层','业务逻辑'),('适配器','归一化调用'),('平台 API','vSphere/KVM/...')]:
        f.write(f'<div class="fi"><div class="fl">{label}</div><div class="fd">{desc}</div></div>\n')
        if label != '平台 API':
            f.write('<div class="fa">&#10132;</div>\n')
    f.write('</div></div>\n')

    f.write('<h2>1.4 部署架构</h2>\n')
    f.write('<div class="cg">\n')
    f.write('<div class="card"><div class="cti">&#127968; 开发环境</div><div class="cbdy"><ul><li>后端：Uvicorn 热重载</li><li>前端：Vite HMR</li><li>数据库：SQLite</li><li>端口：8000 / 5173</li></ul></div></div>\n')
    f.write('<div class="card"><div class="cti">&#127760; 生产环境</div><div class="cbdy"><ul><li>Nginx + SSL/TLS</li><li>Docker Compose</li><li>PostgreSQL</li><li>多副本 Workers</li></ul></div></div>\n')
    f.write('</div>\n')

    # 2. Installation
    f.write('<h1 id="a2">2. 安装与部署</h1>\n')
    f.write('<h2 id="a21">2.1 开发环境安装</h2>\n')
    f.write('<h3>后端安装</h3>\n')
    f.write('<div class="cb"><div class="ch"><span class="cl2">bash</span></div><pre><code><span class="cm"># 安装 Python 依赖</span>\n<span class="va">cd</span> backend\npip install -r requirements.txt\n\n<span class="cm"># 数据库迁移</span>\npython -m alembic upgrade head\n\n<span class="cm"># 启动开发服务器</span>\npython -m uvicorn app.main:app --reload --port <span class="nu">8000</span></code></pre></div>\n')
    f.write('<h3>前端安装</h3>\n')
    f.write('<div class="cb"><div class="ch"><span class="cl2">bash</span></div><pre><code><span class="va">cd</span> frontend\nnpm install\nnpm run dev</code></pre></div>\n')
    f.write('<h3>一键启动脚本</h3>\n')
    f.write('<div class="cb"><div class="ch"><span class="cmdml2">bash</span></div><pre><code><span class="cm"># Windows</span>\nscripts\\start.bat\n\n<span class="cm"># Mac/Linux</span>\n./scripts/start.sh</code></pre></div>\n')

    f.write('<h2 id="a22">2.2 生产环境部署</h2>\n')
    f.write('<h3>Docker Compose 部署</h3>\n')
    f.write('<div class="cb"><div class="ch"><span class="cl2">yaml</span></div><pre><code><span class="kw">version</span>: <span class="st">"3.8"</span>\n<span class="kw">services</span>:\n  <span class="fn">backend</span>:\n    <span class="kw">build</span>: ./backend\n    <span class="kw">ports</span>: [<span class="st">"8000:8000"</span>]\n    <span class="kw">environment</span>:\n      - <span class="fn">DATABASE_URL</span>=postgresql://user:pass@db:5432/sre\n      - <span class="fn">JWT_SECRET_KEY</span>=<span class="va">${JWT_SECRET}</span>\n    <span class="kw">depends_on</span>: [db]\n  <span class="fn">frontend</span>:\n    <span class="kw">build</span>: ./frontend\n    <span class="kw">ports</span>: [<span class="st">"3000:80"</span>]\n  <span class="fn">db</span>:\n    <span class="kw">image</span>: postgres:<span class="nu">15</span>\n    <span class="kw