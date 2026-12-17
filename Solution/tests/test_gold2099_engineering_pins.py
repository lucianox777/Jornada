"""The local 2099 fixture must survive a rebuild of the live checkout."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

MODULE=Path(__file__).parent/'lower38/stage_control.py'
spec=importlib.util.spec_from_file_location('gold2099_stage',MODULE)
stage=importlib.util.module_from_spec(spec);spec.loader.exec_module(stage)

class Gold2099EngineeringPins(unittest.TestCase):
    def test_all_consumers_keep_control_and_original_files_after_atomic_host_rebuild(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);solution=root/'source';build=root/'build'
            binary=build/'Solution/src/Jornada.Linkage.Runner/bin/Release/net10.0'
            binary.mkdir(parents=True)
            for file in ('Jornada.Linkage.Runner.dll','Jornada.Operational.Sql.dll'):
                (binary/file).write_bytes(('CONTROL_'+file).encode())
            for relative in ('tests/Jornada.Integration.Tests','src/Jornada.Api','src/Jornada.Processor.Worker'):
                path=solution/relative/'bin/Release/net10.0';path.mkdir(parents=True)
                for file in ('Jornada.Linkage.Runner.dll','Jornada.Operational.Sql.dll','Own.dll'):
                    (path/file).write_bytes(('SHIPPING_'+file).encode())
            pins=stage.freeze_consumers(solution,build)
            for relative in ('tests/Jornada.Integration.Tests','src/Jornada.Api','src/Jornada.Processor.Worker'):
                path=solution/relative/'bin/Release/net10.0'
                replacement=path/'replacement';replacement.write_bytes(b'REBUILT')
                replacement.replace(path/'Jornada.Linkage.Runner.dll')
                frozen=build/'EngineeringConsumers'/Path(relative).name
                self.assertEqual((frozen/'Jornada.Linkage.Runner.dll').read_bytes(),b'CONTROL_Jornada.Linkage.Runner.dll')
                self.assertEqual((frozen/'Own.dll').read_bytes(),b'SHIPPING_Own.dll')
                self.assertEqual((path/'Jornada.Linkage.Runner.dll').read_bytes(),b'REBUILT')
            self.assertEqual(json.loads((build/'EngineeringConsumers/pins.json').read_bytes()),pins)
            with self.assertRaisesRegex(ValueError,'ENGINEERING_CONSUMERS_ALREADY_SEALED'):
                stage.freeze_consumers(solution,build)

if __name__=='__main__':unittest.main()
