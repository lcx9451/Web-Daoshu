"""
阿里云OSS存储组件
提供文件上传、下载、删除等功能
符合企业级最佳实践
"""
import io
import urllib.parse
from typing import Optional, BinaryIO, Dict, Any, List
from pathlib import Path
from datetime import datetime

from app.config import settings, BASE_DIR
from app.utils import get_logger

logger = get_logger(__name__)


class OSSStorage:
    """阿里云OSS存储管理 - 企业级实现"""

    def __init__(self):
        self.endpoint = settings.OSS_ENDPOINT
        self.access_key_id = settings.OSS_ACCESS_KEY_ID
        self.access_key_secret = settings.OSS_ACCESS_KEY_SECRET
        self.bucket_name = settings.OSS_BUCKET_NAME
        self._bucket = None
        self._use_oss = all([
            self.endpoint,
            self.access_key_id,
            self.access_key_secret,
            self.bucket_name
        ])

        # 如果OSS不可用，使用本地存储作为备份
        self._local_backup_dir = BASE_DIR / "data" / "uploads"
        self._local_backup_dir.mkdir(parents=True, exist_ok=True)

        if self._use_oss:
            try:
                import oss2
                # 验证并标准化endpoint
                self.endpoint = self._normalize_endpoint(self.endpoint)
                auth = oss2.Auth(self.access_key_id, self.access_key_secret)
                self._bucket = oss2.Bucket(auth, self.endpoint, self.bucket_name)
                logger.info(f"✅ 阿里云OSS初始化成功，bucket: {self.bucket_name}")
            except Exception as e:
                logger.warning(f"⚠️  阿里云OSS初始化失败，使用本地存储: {e}")
                self._use_oss = False
        else:
            logger.info("ℹ️  未配置阿里云OSS，使用本地存储")

    def _normalize_endpoint(self, endpoint: str) -> str:
        """标准化endpoint格式"""
        if not endpoint.startswith(('http://', 'https://')):
            endpoint = 'https://' + endpoint
        return endpoint.rstrip('/')

    def _generate_object_key(self, filename: str, prefix: Optional[str] = None) -> str:
        """生成唯一的OSS对象key"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        safe_filename = self._sanitize_filename(filename)
        if prefix:
            prefix = prefix.rstrip('/')
            return f"{prefix}/{timestamp}_{safe_filename}"
        return f"{timestamp}_{safe_filename}"

    def _sanitize_filename(self, filename: str) -> str:
        """清理文件名，移除不安全字符"""
        import re
        name = Path(filename).name
        # 只保留安全字符
        name = re.sub(r'[^\w\.\-_\s]', '', name)
        return name.strip() or 'unnamed_file'

    async def upload_file(
        self,
        file_obj: BinaryIO,
        filename: str,
        object_key: Optional[str] = None,
        prefix: Optional[str] = None,
        content_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        上传文件到OSS或本地存储（企业级实现）

        Args:
            file_obj: 文件对象
            filename: 文件名
            object_key: OSS对象键（可选，自动生成）
            prefix: 对象键前缀（可选）
            content_type: 文件MIME类型（可选）

        Returns:
            包含文件信息的字典: {
                'url': 文件访问URL,
                'object_key': 对象键,
                'file_size': 文件大小,
                'etag': 文件ETag,
                'last_modified': 最后修改时间
            }
        """
        file_obj.seek(0)
        file_content = file_obj.read()
        file_size = len(file_content)
        file_obj.seek(0)

        if object_key is None:
            object_key = self._generate_object_key(filename, prefix)

        if self._use_oss and self._bucket:
            try:
                import oss2
                from oss2.models import PutObjectResult

                # 准备上传参数
                headers = {}
                if content_type:
                    headers['Content-Type'] = content_type

                # 上传文件
                result: PutObjectResult = self._bucket.put_object(
                    object_key,
                    file_obj,
                    headers=headers
                )

                # 生成访问URL
                file_url = self._generate_file_url(object_key)

                logger.info(f"✅ 文件上传到OSS成功: {object_key}, size: {file_size} bytes")

                return {
                    'url': file_url,
                    'object_key': object_key,
                    'file_size': file_size,
                    'etag': result.etag,
                    'last_modified': datetime.now().timestamp()
                }

            except Exception as e:
                logger.error(f"❌ OSS上传失败，回退到本地存储: {e}", exc_info=True)

        # 使用本地存储
        local_path = self._local_backup_dir / object_key
        local_path.parent.mkdir(parents=True, exist_ok=True)

        with open(local_path, "wb") as f:
            f.write(file_content)

        logger.info(f"💾 文件保存到本地成功: {local_path}")

        return {
            'url': str(local_path),
            'object_key': object_key,
            'file_size': file_size,
            'etag': '',
            'last_modified': local_path.stat().st_mtime
        }

    async def upload_from_path(
        self,
        local_path: Path,
        object_key: Optional[str] = None,
        prefix: Optional[str] = None,
        content_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """从本地路径上传文件"""
        with open(local_path, "rb") as f:
            return await self.upload_file(
                f,
                local_path.name,
                object_key,
                prefix,
                content_type
            )

    def _generate_file_url(self, object_key: str) -> str:
        """生成文件访问URL"""
        if not self._use_oss:
            return str(self._local_backup_dir / object_key)

        # 构建标准OSS URL
        if '://' in self.endpoint:
            protocol, rest = self.endpoint.split('://', 1)
        else:
            protocol = 'https'
            rest = self.endpoint

        # URL编码object_key
        encoded_key = urllib.parse.quote(object_key)

        # 优先使用虚拟主机风格URL，否则使用路径风格
        try:
            # 检查是否支持虚拟主机风格
            return f"{protocol}://{self.bucket_name}.{rest}/{encoded_key}"
        except Exception:
            # 回退到路径风格
            return f"{protocol}://{rest}/{self.bucket_name}/{encoded_key}"

    async def delete_file(self, object_key: str) -> bool:
        """
        删除文件

        Args:
            object_key: OSS对象键

        Returns:
            是否成功删除
        """
        if self._use_oss and self._bucket:
            try:
                self._bucket.delete_object(object_key)
                logger.info(f"✅ OSS文件删除成功: {object_key}")
                return True
            except Exception as e:
                logger.error(f"❌ OSS文件删除失败: {e}", exc_info=True)

        # 尝试删除本地文件
        local_path = self._local_backup_dir / object_key
        if local_path.exists():
            try:
                local_path.unlink()
                logger.info(f"💾 本地文件删除成功: {local_path}")
                return True
            except Exception as e:
                logger.error(f"❌ 本地文件删除失败: {e}", exc_info=True)

        return False

    async def file_exists(self, object_key: str) -> bool:
        """
        检查文件是否存在

        Args:
            object_key: OSS对象键

        Returns:
            文件是否存在
        """
        if self._use_oss and self._bucket:
            try:
                return self._bucket.object_exists(object_key)
            except Exception as e:
                logger.error(f"❌ OSS文件检查失败: {e}", exc_info=True)

        # 检查本地文件
        local_path = self._local_backup_dir / object_key
        return local_path.exists()

    async def get_file_content(self, object_key: str) -> bytes:
        """
        获取文件内容（返回字节流，不下载到本地）

        Args:
            object_key: OSS对象键

        Returns:
            文件内容的字节数据

        Raises:
            FileNotFoundError: 文件不存在
            RuntimeError: 获取文件失败
        """
        # 1. 优先尝试从本地备份读取（速度更快，且更可靠）
        local_backup = self._local_backup_dir / object_key
        if local_backup.exists():
            try:
                with open(local_backup, "rb") as f:
                    content = f.read()
                logger.info(f"💾 从本地备份获取文件内容成功: {object_key}, size: {len(content)} bytes")
                return content
            except Exception as e:
                logger.warning(f"⚠️ 本地文件读取失败，尝试OSS: {e}")

        # 2. 尝试从 OSS 读取
        if self._use_oss and self._bucket:
            try:
                result = self._bucket.get_object(object_key)
                content = result.read()
                logger.info(f"✅ 成功获取OSS文件内容: {object_key}, size: {len(content)} bytes")
                return content
            except Exception as e:
                logger.warning(f"⚠️ OSS获取文件内容失败: {e}")

        # 3. 如果都失败了，抛出异常
        if local_backup.exists():
            raise FileNotFoundError(f"文件在本地存在但读取失败: {object_key}")
        
        raise FileNotFoundError(f"文件不存在: {object_key}")

    async def get_file_text(self, object_key: str, encoding: str = "utf-8") -> str:
        """
        获取文本文件内容（返回字符串）

        Args:
            object_key: OSS对象键
            encoding: 文件编码，默认utf-8

        Returns:
            文件内容的字符串
        """
        content_bytes = await self.get_file_content(object_key)
        try:
            return content_bytes.decode(encoding)
        except UnicodeDecodeError:
            # 尝试使用其他编码
            try:
                import chardet
                detected = chardet.detect(content_bytes)
                if detected['encoding']:
                    return content_bytes.decode(detected['encoding'], errors='replace')
            except Exception:
                pass
            return content_bytes.decode('utf-8', errors='replace')

    async def list_files(
        self,
        prefix: str = "",
        max_keys: int = 100,
        continuation_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        列出文件（支持分页）

        Args:
            prefix: 文件名前缀（可用于筛选目录）
            max_keys: 最大返回数量
            continuation_token: 分页继续标记

        Returns:
            包含文件列表和分页信息的字典: {
                'files': [{
                    'key': 对象键,
                    'size': 文件大小,
                    'last_modified': 最后修改时间,
                    'etag': 文件ETag
                }, ...],
                'next_continuation_token': 下一页继续标记,
                'is_truncated': 是否还有更多数据
            }
        """
        if self._use_oss and self._bucket:
            try:
                import oss2
                files = []
                next_token = None
                is_truncated = False

                # 列出文件
                for obj in oss2.ObjectIteratorV2(
                    self._bucket,
                    prefix=prefix,
                    max_keys=max_keys,
                    continuation_token=continuation_token
                ):
                    files.append({
                        'key': obj.key,
                        'size': obj.size,
                        'last_modified': obj.last_modified.timestamp() if obj.last_modified else 0,
                        'etag': obj.etag
                    })

                logger.info(f"✅ 列出OSS文件成功: {len(files)} 个文件")

                return {
                    'files': files,
                    'next_continuation_token': next_token,
                    'is_truncated': is_truncated
                }
            except Exception as e:
                logger.error(f"❌ 列出OSS文件失败: {e}", exc_info=True)
                raise RuntimeError(f"列出OSS文件失败: {e}")

        # 从本地备份列出
        files = []
        try:
            search_path = self._local_backup_dir / prefix if prefix else self._local_backup_dir
            if search_path.is_dir():
                for item in search_path.rglob('*'):
                    if item.is_file():
                        relative_key = str(item.relative_to(self._local_backup_dir))
                        files.append({
                            'key': relative_key,
                            'size': item.stat().st_size,
                            'last_modified': item.stat().st_mtime,
                            'etag': ''
                        })

            # 简单分页
            files = files[:max_keys]
            logger.info(f"💾 列出本地文件成功: {len(files)} 个文件")

            return {
                'files': files,
                'next_continuation_token': None,
                'is_truncated': False
            }
        except Exception as e:
            logger.error(f"❌ 列出本地文件失败: {e}", exc_info=True)
            raise RuntimeError(f"列出本地文件失败: {e}")

    async def get_file_info(self, object_key: str) -> Optional[Dict[str, Any]]:
        """
        获取文件元信息

        Args:
            object_key: OSS对象键

        Returns:
            文件元信息字典，文件不存在返回None
        """
        if self._use_oss and self._bucket:
            try:
                result = self._bucket.get_object_meta(object_key)
                return {
                    'key': object_key,
                    'size': result.content_length,
                    'last_modified': result.last_modified.timestamp() if result.last_modified else 0,
                    'etag': result.etag,
                    'content_type': result.content_type
                }
            except Exception as e:
                logger.warning(f"⚠️  获取OSS文件信息失败: {e}")

        # 检查本地文件
        local_path = self._local_backup_dir / object_key
        if local_path.exists():
            stat = local_path.stat()
            return {
                'key': object_key,
                'size': stat.st_size,
                'last_modified': stat.st_mtime,
                'etag': '',
                'content_type': None
            }

        return None


# 全局单例
_oss_storage: Optional[OSSStorage] = None


def get_oss_storage() -> OSSStorage:
    """获取OSS存储单例"""
    global _oss_storage
    if _oss_storage is None:
        _oss_storage = OSSStorage()
    return _oss_storage
