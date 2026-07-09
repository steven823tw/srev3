# Build SREv4 Admin Manual - assembles fragments into admin.html
import os

base = r'C:\Users\steven\Downloads\SREv4\docs'
out = os.path.join(base, 'admin.html')

fragments = [
    '_admin_css.txt',
    '_admin_header.html',
    '_admin_s1_architecture.html',
    '_admin_s2_install.html',
    '_admin_s3_database.html',
    '_admin_s4_rbac.html',
    '_admin_s5_adapter.html',
    '_admin_s6_security.html',
    '_admin_s7_monitoring.html',
    '_admin_s8_troubleshoot.html',
    '_admin_s9_api.html',
    '_admin_s10_devguide.html',
]

with open(out, 'w', encoding='utf-8') as f:
    f.write('<!DOCTYPE html>\n<html lang="zh-CN"><head><meta charset="UTF-8">\n')
    f.write('<meta name="viewport" content="width=device-width, initial-scale=1.0">\n')
    f.write('<title>SREv4 系统管理手册</title>\n')

    for frag in fragments:
        path = os.path.join(base, frag)
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as fr:
                f.write(fr.read())
            f.write('\n')

    f.write('\n</body></html>')

size = os.path.getsize(out)
print(f'Generated: {out} ({size} bytes)')
