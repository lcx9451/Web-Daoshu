#!/usr/bin/env python
"""
创建超级用户脚本
===============

用于在数据库中创建第一个管理员账户
"""
import asyncio
import sys
from getpass import getpass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config.config import settings
from app.models.user import User
from app.utils.security import get_password_hash


async def create_superuser(
    email: str,
    username: str,
    password: str
) -> User:
    """
    创建超级用户

    Args:
        email: 用户邮箱
        username: 用户名
        password: 明文密码

    Returns:
        User: 创建的超级用户对象
    """
    engine = create_async_engine(settings.DATABASE_URL)
    async_session = sessionmaker(engine, class_=AsyncSession)

    async with async_session() as session:
        result = await session.execute(select(User).where(
            (User.email == email) | (User.username == username)
        ))
        existing = result.scalar_one_or_none()

        if existing:
            print(f"[!] 用户已存在: {existing.email} / {existing.username}")
            await engine.dispose()
            return existing

        user = User(
            email=email,
            username=username,
            hashed_password=get_password_hash(password),
            is_active=True,
            is_superuser=True
        )

        session.add(user)
        await session.commit()
        await session.refresh(user)

    await engine.dispose()
    return user


def main():
    print("=" * 50)
    print("  创建超级用户")
    print("=" * 50)
    print()

    email = input("邮箱: ").strip()
    if not email:
        print("[!] 邮箱不能为空")
        sys.exit(1)

    username = input("用户名: ").strip()
    if not username:
        print("[!] 用户名不能为空")
        sys.exit(1)

    password = getpass("密码: ")
    if len(password) < 6:
        print("[!] 密码长度不能少于 6 个字符")
        sys.exit(1)

    confirm_password = getpass("确认密码: ")
    if password != confirm_password:
        print("[!] 两次输入的密码不一致")
        sys.exit(1)

    try:
        user = asyncio.run(create_superuser(email, username, password))
        print(f"\n[+] 超级用户创建成功!")
        print(f"    ID: {user.id}")
        print(f"    邮箱: {user.email}")
        print(f"    用户名: {user.username}")
    except Exception as e:
        print(f"\n[!] 创建失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
