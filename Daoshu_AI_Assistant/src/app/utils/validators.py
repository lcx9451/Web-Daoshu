"""
数据验证工具模块
==============

提供各种数据验证函数，包括：
- 邮箱验证
- 密码强度验证
- 手机号验证
- 用户名验证
- URL 验证
"""

import re
from typing import Tuple


def is_valid_email(email: str) -> bool:
    """
    验证邮箱格式是否有效

    Args:
        email: 邮箱地址字符串

    Returns:
        bool: 邮箱格式是否有效

    Examples:
        >>> is_valid_email("user@example.com")
        True
        >>> is_valid_email("invalid-email")
        False
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def is_valid_password(password: str) -> Tuple[bool, str]:
    """
    验证密码强度

    密码必须满足：
    - 至少 8 个字符
    - 至少包含一个大写字母
    - 至少包含一个小写字母
    - 至少包含一个数字
    - 可选择包含特殊字符

    Args:
        password: 密码字符串

    Returns:
        Tuple[bool, str]: (是否有效, 错误信息或成功信息)

    Examples:
        >>> is_valid_password("Pass1234")
        (True, "密码强度合格")
        >>> is_valid_password("pass")
        (False, "密码长度至少需要 8 个字符")
    """
    if len(password) < 8:
        return False, "密码长度至少需要 8 个字符"
    
    if not re.search(r'[A-Z]', password):
        return False, "密码需要包含至少一个大写字母"
    
    if not re.search(r'[a-z]', password):
        return False, "密码需要包含至少一个小写字母"
    
    if not re.search(r'[0-9]', password):
        return False, "密码需要包含至少一个数字"
    
    # 可选：检查是否包含特殊字符
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return True, "密码强度合格（建议添加特殊字符增强安全性）"
    
    return True, "密码强度优秀"


def is_valid_phone(phone: str) -> bool:
    """
    验证中国大陆手机号格式

    Args:
        phone: 手机号字符串

    Returns:
        bool: 手机号格式是否有效

    Examples:
        >>> is_valid_phone("13800138000")
        True
        >>> is_valid_phone("12345678901")
        False
    """
    pattern = r'^1[3-9]\d{9}$'
    return re.match(pattern, phone) is not None


def is_valid_username(username: str) -> Tuple[bool, str]:
    """
    验证用户名格式

    用户名规则：
    - 长度 3-20 个字符
    - 只能包含字母、数字、下划线
    - 不能以数字开头

    Args:
        username: 用户名

    Returns:
        Tuple[bool, str]: (是否有效, 错误信息或成功信息)

    Examples:
        >>> is_valid_username("user_123")
        (True, "用户名格式有效")
        >>> is_valid_username("123user")
        (False, "用户名不能以数字开头")
    """
    if len(username) < 3:
        return False, "用户名长度至少需要 3 个字符"
    
    if len(username) > 20:
        return False, "用户名长度不能超过 20 个字符"
    
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', username):
        return False, "用户名只能包含字母、数字、下划线，且不能以数字开头"
    
    return True, "用户名格式有效"


def is_valid_url(url: str) -> bool:
    """
    验证 URL 格式

    Args:
        url: URL 字符串

    Returns:
        bool: URL 格式是否有效

    Examples:
        >>> is_valid_url("https://example.com")
        True
        >>> is_valid_url("not-a-url")
        False
    """
    pattern = r'^https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+'
    return re.match(pattern, url) is not None


def is_valid_chinese_name(name: str) -> bool:
    """
    验证中文姓名格式

    Args:
        name: 姓名

    Returns:
        bool: 是否有效中文姓名

    Examples:
        >>> is_valid_chinese_name("张三")
        True
        >>> is_valid_chinese_name("Zhang San")
        False
    """
    pattern = r'^[\u4e00-\u9fa5]{2,10}$'
    return re.match(pattern, name) is not None


def validate_password_strength(password: str) -> dict:
    """
    详细评估密码强度

    返回详细的密码强度评估信息

    Args:
        password: 密码字符串

    Returns:
        dict: 包含各维度评分的字典

    Examples:
        >>> validate_password_strength("Pass1234!")
        {
            'length': True,
            'uppercase': True,
            'lowercase': True,
            'digit': True,
            'special': True,
            'score': 100,
            'level': 'excellent'
        }
    """
    result = {
        'length': len(password) >= 8,
        'uppercase': bool(re.search(r'[A-Z]', password)),
        'lowercase': bool(re.search(r'[a-z]', password)),
        'digit': bool(re.search(r'[0-9]', password)),
        'special': bool(re.search(r'[!@#$%^&*(),.?":{}|<>]', password)),
    }
    
    # 计算分数
    score = 0
    if result['length']:
        score += 20
    if result['uppercase']:
        score += 20
    if result['lowercase']:
        score += 20
    if result['digit']:
        score += 20
    if result['special']:
        score += 20
    
    # 确定等级
    if score >= 100:
        level = 'excellent'
    elif score >= 80:
        level = 'good'
    elif score >= 60:
        level = 'fair'
    else:
        level = 'weak'
    
    result['score'] = score
    result['level'] = level
    
    return result
