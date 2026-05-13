import re

# 读取文件
with open('src/app/static/index.html', encoding='utf-8') as f:
    content = f.read()

# 检查未闭合的字符串
lines = content.split('\n')
for i, line in enumerate(lines, 1):
    # 检查单引号
    single_quotes = line.count("'")
    if single_quotes % 2 != 0:
        print(f'Line {i}: Odd number of single quotes - {single_quotes}')
    
    # 检查双引号
    double_quotes = line.count('"')
    if double_quotes % 2 != 0:
        print(f'Line {i}: Odd number of double quotes - {double_quotes}')
    
    # 检查反引号
    backticks = line.count('`')
    if backticks % 2 != 0:
        print(f'Line {i}: Odd number of backticks - {backticks}')
    
    # 检查圆括号
    open_paren = line.count('(')
    close_paren = line.count(')')
    if open_paren != close_paren:
        print(f'Line {i}: Parentheses mismatch - {open_paren} vs {close_paren}')
    
    # 检查花括号
    open_brace = line.count('{')
    close_brace = line.count('}')
    if open_brace != close_brace:
        print(f'Line {i}: Braces mismatch - {open_brace} vs {close_brace}')
    
    # 检查方括号
    open_bracket = line.count('[')
    close_bracket = line.count(']')
    if open_bracket != close_bracket:
        print(f'Line {i}: Brackets mismatch - {open_bracket} vs {close_bracket}')

print('Done checking syntax')
