class Transitions:
    @staticmethod
    def build_ken_burns_filter(duration_sec: float, motion_type: str = "zoom_in", fps: int = 30) -> str:
        """
        Construct FFmpeg zoompan filter for subtle, elegant Ken Burns effect on vertical 1080x1920 video.
        """
        total_frames = int(duration_sec * fps)
        if motion_type == "zoom_in":
            # Zoom from 1.0 to 1.15 centered
            return f"zoompan=z='min(zoom+0.0006,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s=1080x1920:fps={fps}"
        elif motion_type == "zoom_out":
            # Start at 1.15 and zoom down to 1.0
            return f"zoompan=z='if(lte(zoom,1.0),1.0,max(1.001,1.15-0.0006*on))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s=1080x1920:fps={fps}"
        elif motion_type == "pan_up":
            return f"zoompan=z='1.10':x='iw/2-(iw/zoom/2)':y='if(lte(on,1),(ih-ih/zoom),max(0,(ih-ih/zoom)-0.4*on))':d={total_frames}:s=1080x1920:fps={fps}"
        else:
            # Subtle default zoom
            return f"zoompan=z='min(zoom+0.0005,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s=1080x1920:fps={fps}"
