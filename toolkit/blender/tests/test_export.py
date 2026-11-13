import tempfile
import unittest
from pathlib import Path

import bpy

from toolkit.blender import export, geometry as geo, materials as mat, reset_scene, validate


class Export(unittest.TestCase):
    def setUp(self):
        reset_scene()
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.asset = geo.box("crate", (1.0, 2.0, 3.0), location=(0.0, 0.0, 4.0))
        self.asset.data.materials.append(mat.pbr("Wood", (0.3, 0.2, 0.1)))
        self.asset.data.materials.append(mat.metal("Iron"))
        self.asset.data.polygons[0].material_index = 1
        geo.uv_unwrap(self.asset)
        geo.pivot_to_origin(self.asset)
        export.stamp([self.asset], export.provenance("tests/test_export.py", asset_id="crate"))

    def test_fbx_matches_blender(self):
        path = export.fbx(Path(self.tmp.name) / "crate.fbx", [self.asset])
        self.assertEqual(validate.fbx_issues(path, self.asset), [])

    def test_unbaked_axis_conversion_is_caught(self):
        path = export.fbx(Path(self.tmp.name) / "rotated.fbx", [self.asset], bake_space_transform=False)
        self.assertIn("Lcl Rotation", " ".join(validate.fbx_issues(path, self.asset)))

    def test_z_up_export_is_caught(self):
        path = export.fbx(Path(self.tmp.name) / "zup.fbx", [self.asset], axis_up="Z", axis_forward="Y")
        self.assertIn("GlobalSettings UpAxis", " ".join(validate.fbx_issues(path, self.asset)))

    def test_provenance_is_stamped_on_objects_and_scene(self):
        info = export.provenance("tests/test_export.py", asset_id="crate")
        self.assertEqual(info["blender"], bpy.app.version_string)
        self.assertTrue(info["toolkit_commit"])
        self.assertEqual(self.asset["woo_asset_id"], "crate")
        self.assertEqual(bpy.context.scene["woo_generator"], "tests/test_export.py")
