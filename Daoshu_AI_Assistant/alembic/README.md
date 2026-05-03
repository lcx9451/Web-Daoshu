# 数据库迁移 (Alembic)

## 概述

使用 Alembic 管理数据库架构变更，支持版本控制和回滚。

## 快速开始

### 初始化迁移环境

如果需要重新初始化：

```bash
  alembic init alembic
```

### 创建新迁移

自动生成迁移脚本（基于模型变更）：

```bash
  alembic revision --autogenerate -m "描述变更的信息"
```

手动创建迁移脚本：

```bash
  alembic revision -m "描述变更的信息"
```

### 执行迁移

升级到最新版本：

```bash
  alembic upgrade head
```

升级到指定版本：

```bash
  alembic upgrade <revision_id>
```

升级 N 个版本：

```bash
  alembic upgrade +N
```

### 回滚迁移

回滚到上一个版本：

```bash
  alembic downgrade -1
```

回滚到指定版本：

```bash
  alembic downgrade <revision_id>
```

回滚到初始状态：

```bash
  alembic downgrade base
```

### 查看迁移历史

```bash
  alembic history
```

查看当前版本：

```bash
  alembic current
```

## 迁移示例

### 创建表

```python
def upgrade() -> None:
    op.create_table(
        'my_table',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

def downgrade() -> None:
    op.drop_table('my_table')
```

### 添加列

```python
def upgrade() -> None:
    op.add_column('users', sa.Column('phone', sa.String(), nullable=True))

def downgrade() -> None:
    op.drop_column('users', 'phone')
```

### 添加索引

```python
def upgrade() -> None:
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)

def downgrade() -> None:
    op.drop_index(op.f('ix_users_email'), table_name='users')
```

## 注意事项

1. **始终检查自动生成的迁移脚本** - `--autogenerate` 可能会有遗漏
2. **备份数据库** - 在执行迁移前确保有备份
3. **先在测试环境运行** - 在生产环境执行前先在测试环境验证
4. **使用有意义的迁移信息** - 清晰描述变更内容
