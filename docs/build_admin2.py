# Build SREv4 admin manual - generates admin.html
import os

base = r'C:\Users\steven\Downloads\SREv4\docs'
out = os.path.join(base, 'admin.html')

def w(f, s):
    f.write(s)

with open(out, 'w', encoding='utf-8') as f:
    w(f, '<!DOCTYPE html>\n<html lang="zh-CN"><head><meta charset="UTF-8">\n')
    w(f, '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n')
    w(f, '<title>SREv4 系统管理手册</title>\n')

with open(os.path.join(base, '_admin_css.txt'), 'r', encoding='utf-8') as css:
    css_content = css.read()

with open(out, 'a', encoding='utf-8') as f:
    w(f, css_content)
    w(f, '</head><body>\n')
    w(f, '<button class="mt" onclick="document.querySelector(\'.sb\').classList.toggle(\'open\')">&#9776;</button>\n')

print('step1 done')
