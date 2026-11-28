import shutil
import uuid
from pathlib import Path
from typing import Dict, Any, Optional, List
from config import VIDEOS_DIR, AUDIO_DIR, IMAGES_DIR
from backend.database import SessionLocal
from backend.models import Project, Script, Scene, SceneImage, VideoFile
from backend.video.ffmpeg_engine import FFmpegEngine
from backend.video.transitions import Transitions
from backend.video.subtitle_generator import SubtitleGenerator
from backend.video.audio_mixer import AudioMixer
from backend.tts.tts_manager import TTSManager
from backend.images.image_processor import generate_fallback_news_card
from backend.settings import SettingsManager
from backend.workers.signals import signals
from backend.utils.logger import get_logger

logger = get_logger("video_composer")

class VideoComposer:
    @staticmethod
    def compose_video(project_id: str, task_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Complete render pipeline:
        1. Fetch scenes and assets.
        2. Synthesize audio for each scene if not present.
        3. Render individual video clips with Ken Burns zoompan.
        4. Concatenate scene clips.
        5. Merge audio and mix background music.
        6. Burn ASS subtitles.
        7. Produce final MP4 video.
        """
        db = SessionLocal()
        temp_files: List[Path] = []
        try:
            project = db.query(Project).filter(Project.id == project_id).first()
            if not project:
                raise ValueError("Không tìm thấy dự án.")

            script = db.query(Script).filter(Script.project_id == project_id).first()
            if not script:
                raise ValueError("Dự án chưa có kịch bản.")

            scenes = db.query(Scene).filter(Scene.script_id == script.id).order_by(Scene.scene_order).all()
            if not scenes:
                raise ValueError("Kịch bản không có phân cảnh nào.")

            signals.emit("log", f"Bắt đầu render video cho dự án: '{project.title}' ({len(scenes)} scenes)")

            scene_clips = []
            scene_audios = []
            scene_timings = []
            current_time = 0.0

            total_scenes = len(scenes)

            for idx, scene in enumerate(scenes):
                if task_id:
                    from backend.workers.task_manager import task_manager
                    pct = int(((idx) / (total_scenes * 2)) * 100)
                    task_manager.update_progress(
                        task_id,
                        progress=pct,
                        step=f"Xử lý Scene [{idx+1}/{total_scenes}]",
                        message=f"Tạo audio & hiệu ứng chuyển động scene {idx+1}..."
                    )

                # 1. Synthesize audio for scene
                audio_res = TTSManager.synthesize_speech(
                    text=scene.narration,
                    output_prefix=f"p_{project_id[:6]}_s{scene.scene_order}"
                )
                audio_path = Path(audio_res["file_path"])
                audio_dur = audio_res["duration"]
                scene.duration = max(3.0, audio_dur)
                scene_audios.append(audio_path)

                scene_timings.append({
                    "start_time": current_time,
                    "duration": scene.duration,
                    "text": scene.subtitle or scene.narration
                })
                current_time += scene.duration

                # 2. Get image for scene
                selected_img = db.query(SceneImage).filter(SceneImage.scene_id == scene.id, SceneImage.is_selected == True).first()
                if selected_img and selected_img.crop_path and Path(selected_img.crop_path).exists():
                    img_path = Path(selected_img.crop_path)
                elif selected_img and selected_img.local_path and Path(selected_img.local_path).exists():
                    img_path = Path(selected_img.local_path)
                else:
                    # Fallback card
                    img_path = generate_fallback_news_card(scene.narration[:100], "TIN NÓNG")

                # 3. Render single scene video clip with Ken Burns
                motion = "zoom_in" if idx % 2 == 0 else "zoom_out"
                ken_burns = Transitions.build_ken_burns_filter(scene.duration, motion_type=motion)
                
                clip_out = VIDEOS_DIR / f"temp_clip_{project_id[:6]}_{idx}.mp4"
                temp_files.append(clip_out)

                clip_args = [
                    "-loop", "1",
                    "-i", str(img_path),
                    "-vf", ken_burns,
                    "-t", str(scene.duration),
                    "-c:v", "libx264",
                    "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p",
                    "-r", "30",
                    str(clip_out)
                ]
                FFmpegEngine.run_command(clip_args)
                scene_clips.append(clip_out)

            db.commit()

            # 4. Concatenate scene video clips
            if task_id:
                from backend.workers.task_manager import task_manager
                task_manager.update_progress(task_id, 65, step="Ghép nối video & âm thanh...")

            concat_txt = VIDEOS_DIR / f"concat_{project_id[:6]}.txt"
            temp_files.append(concat_txt)
            with open(concat_txt, "w", encoding="utf-8") as f:
                for c in scene_clips:
                    safe_p = str(c.resolve()).replace("\\", "/")
                    f.write(f"file '{safe_p}'\n")

            merged_video = VIDEOS_DIR / f"temp_merged_{project_id[:6]}.mp4"
            temp_files.append(merged_video)

            FFmpegEngine.run_command([
                "-f", "concat",
                "-safe", "0",
                "-i", str(concat_txt),
                "-c", "copy",
                str(merged_video)
            ])

            # 5. Concatenate audio
            merged_voice = AUDIO_DIR / f"temp_voice_{project_id[:6]}.aac"
            temp_files.append(merged_voice)
            AudioMixer.concatenate_audio_files(scene_audios, merged_voice)

            # 6. Generate Subtitles ASS
            if task_id:
                from backend.workers.task_manager import task_manager
                task_manager.update_progress(task_id, 80, step="Tạo phụ đề nghệ thuật...")

            sub_file = VIDEOS_DIR / f"temp_sub_{project_id[:6]}.ass"
            temp_files.append(sub_file)
            SubtitleGenerator.generate_ass(
                scene_timings=scene_timings,
                output_file=sub_file,
                font_name=SettingsManager.get("subtitle_font", "Arial"),
                font_size=SettingsManager.get("subtitle_font_size", 54),
                primary_color=SettingsManager.get("subtitle_primary_color", "&H00FFFFFF")
            )

            # 7. Final Composite with ASS subtitles and audio
            if task_id:
                from backend.workers.task_manager import task_manager
                task_manager.update_progress(task_id, 90, step="Xuất video MP4 chuẩn 9:16...")

            final_mp4_name = f"video_{project_id[:8]}_{int(current_time)}s.mp4"
            final_mp4_path = VIDEOS_DIR / final_mp4_name

            # Escape path for FFmpeg subtitles filter
            # In Windows: C\:/path/to/sub.ass
            sub_escaped = str(sub_file.resolve()).replace("\\", "/").replace(":", "\\:")
            vf_filter = f"subtitles='{sub_escaped}'"

            final_args = [
                "-i", str(merged_video),
                "-i", str(merged_voice),
                "-vf", vf_filter,
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "22",
                "-c:a", "aac",
                "-b:a", "192k",
                "-pix_fmt", "yuv420p",
                "-shortest",
                str(final_mp4_path)
            ]
            FFmpegEngine.run_command(final_args)

            # Record in database
            file_size = final_mp4_path.stat().st_size if final_mp4_path.exists() else 0
            vid_record = VideoFile(
                project_id=project_id,
                output_path=str(final_mp4_path),
                resolution="1080x1920",
                fps=30,
                duration_seconds=current_time,
                file_size_bytes=file_size,
                render_template=project.template_name
            )
            db.add(vid_record)
            project.status = "completed"
            project.duration = current_time
            db.commit()

            # Clean up temporary files
            for tf in temp_files:
                try:
                    tf.unlink(missing_ok=True)
                except Exception:
                    pass

            signals.emit("log", f"Render hoàn tất: {final_mp4_name} ({current_time:.1f}s, {file_size/(1024*1024):.2f} MB)")
            return {
                "success": True,
                "project_id": project_id,
                "video_path": str(final_mp4_path),
                "duration": current_time,
                "file_size": file_size
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Render failed for project {project_id}: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            db.close()
