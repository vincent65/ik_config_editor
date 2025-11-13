"""Skeleton loader module for loading skeleton data from various sources."""

import json
from typing import Dict, Tuple, List
import numpy as np


class SkeletonLoader:
    """Load skeleton data from various sources into a unified format.

    Unified format: {body_name: {"position": [x,y,z], "orientation": [w,x,y,z]}}
    """

    @staticmethod
    def from_json(path: str) -> Dict[str, Dict[str, List[float]]]:
        """Load skeleton from JSON file.

        Expected JSON format (from generate_mjcf_skeleton.py or generate_smpl_skeleton.py):
        {
            "body_name": [[x, y, z], [w, x, y, z]],
            ...
        }

        Args:
            path: Path to JSON file

        Returns:
            Dictionary mapping body names to position and orientation
        """
        with open(path, 'r') as f:
            data = json.load(f)

        # Convert to unified format
        skeleton = {}
        for body_name, (position, orientation) in data.items():
            skeleton[body_name] = {
                "position": list(position) if isinstance(position, (list, tuple, np.ndarray)) else position,
                "orientation": list(orientation) if isinstance(orientation, (list, tuple, np.ndarray)) else orientation
            }

        return skeleton

    @staticmethod
    def from_mjcf(xml_path: str) -> Dict[str, Dict[str, List[float]]]:
        """Load skeleton directly from MuJoCo XML file.

        Args:
            xml_path: Path to MuJoCo XML file

        Returns:
            Dictionary mapping body names to position and orientation
        """
        import mujoco as mj

        # Load model and initialize data
        model = mj.MjModel.from_xml_path(xml_path)
        data = mj.MjData(model)
        mj.mj_forward(model, data)

        skeleton = {}
        for body_id in range(model.nbody):
            body = model.body(body_id)
            position = data.xpos[body_id].tolist()
            orientation = data.xquat[body_id].tolist()

            skeleton[body.name] = {
                "position": position,
                "orientation": orientation
            }

        return skeleton

    @staticmethod
    def from_smplx(npz_path: str, body_model_path: str) -> Dict[str, Dict[str, List[float]]]:
        """Load skeleton from SMPL-X file in rest pose.

        Args:
            npz_path: Path to SMPL-X .npz file
            body_model_path: Path to SMPL-X body model directory

        Returns:
            Dictionary mapping body names to position and orientation
        """
        from general_motion_retargeting.utils.smpl import load_smplx_file, get_smplx_data

        # Load SMPL-X data and model
        smplx_data, body_model, smplx_output, human_height = load_smplx_file(
            npz_path, body_model_path
        )

        # Get joint positions and orientations for the first frame
        skeleton_data = get_smplx_data(smplx_data, body_model, smplx_output, curr_frame=0)

        # Convert to unified format
        skeleton = {}
        for joint_name, (position, orientation) in skeleton_data.items():
            skeleton[joint_name] = {
                "position": position.tolist() if hasattr(position, 'tolist') else list(position),
                "orientation": orientation.tolist() if hasattr(orientation, 'tolist') else list(orientation)
            }

        return skeleton

    @staticmethod
    def load(path: str, skeleton_type: str = "auto") -> Dict[str, Dict[str, List[float]]]:
        """Load skeleton with automatic type detection.

        Args:
            path: Path to skeleton file
            skeleton_type: Type of skeleton ("json", "mjcf", "smplx", or "auto")

        Returns:
            Dictionary mapping body names to position and orientation
        """
        if skeleton_type == "auto":
            # Auto-detect based on file extension
            if path.endswith('.json'):
                skeleton_type = "json"
            elif path.endswith('.xml'):
                skeleton_type = "mjcf"
            elif path.endswith('.npz'):
                skeleton_type = "smplx"
            else:
                raise ValueError(f"Cannot auto-detect skeleton type for file: {path}")

        if skeleton_type == "json":
            return SkeletonLoader.from_json(path)
        elif skeleton_type == "mjcf":
            return SkeletonLoader.from_mjcf(path)
        elif skeleton_type == "smplx":
            raise ValueError("SMPL-X loading requires body_model_path. Use from_smplx() directly.")
        else:
            raise ValueError(f"Unknown skeleton type: {skeleton_type}")
