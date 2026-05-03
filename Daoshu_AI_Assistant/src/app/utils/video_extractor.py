import asyncio
import cv2
import os
from pathlib import Path
from typing import List

class VideoFrameExtractor:
    """本地视频抽关键帧工具，适配通义VL视频理解格式"""
    def __init__(self, output_dir: str = "./temp_frames"):
        self.output_dir = Path(output_dir)
        # 自动创建输出目录
        self.output_dir.mkdir(exist_ok=True)

    def _extract_sync(self, video_path: str, num_frames: int = 5) -> List[str]:
        """同步抽帧核心（CV2不支持异步，用线程封装）"""
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"视频文件不存在: {video_path}")

        # 打开视频
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise RuntimeError(f"无法打开视频: {video_path}")

        # 获取视频总帧数、帧率
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        num_frames = min(num_frames, total_frames)  # 防止抽帧数量超过总帧数
        if num_frames <= 0:
            num_frames = 1

        # 计算均匀间隔
        interval = total_frames // num_frames
        frame_paths = []

        for i in range(num_frames):
            # 定位到目标帧
            cap.set(cv2.CAP_PROP_POS_FRAMES, i * interval)
            ret, frame = cap.read()
            if not ret:
                break

            # 保存帧图片
            frame_name = f"frame_{i+1:02d}.jpg"
            save_path = str(self.output_dir / frame_name)
            cv2.imwrite(save_path, frame)
            frame_paths.append(save_path)

        cap.release()
        return frame_paths

    async def extract_async(self, video_path: str, num_frames: int = 5) -> List[str]:
        """异步抽帧（推荐使用，不阻塞事件循环）"""
        return await asyncio.to_thread(
            self._extract_sync,
            video_path=video_path,
            num_frames=num_frames
        )

    async def get_vl_video_frames(self, video_path: str, num_frames: int = 4) -> List[str]:
        """
        🔥 直接生成你代码需要的视频帧列表
        输出格式：["frame1.jpg", "frame2.jpg", ...]
        可直接赋值给 question 中的 video 字段
        """
        return await self.extract_async(video_path, num_frames)