"""Selected-source archive correctness and local API access acceptance."""
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi.testclient import TestClient
from securecloud.access import AccessSettings
from securecloud.app import create_app
from securecloud.review_package import describe_package, build_package, PackageError, SnapshotChanged, MAX_FILE_BYTES


class PackageFiles(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        (self.root/'securecloud').mkdir();(self.root/'fixtures').mkdir()
        self.source=self.root/'securecloud/example.py';self.source.write_text('VALUE = "generated"\n',encoding='utf-8')
        self.paths=['securecloud/example.py','fixtures/review-package-catalog.json'];self.catalog()

    def catalog(self,paths=None,version=1):
        (self.root/'fixtures/review-package-catalog.json').write_text(json.dumps({'format_version':version,'paths':self.paths if paths is None else paths}),encoding='utf-8')

    def test_manifest_matches_every_selected_byte(self):
        status=describe_package(self.root);package=build_package(self.root,status['content_id'])
        with ZipFile(io.BytesIO(package.data)) as archive:
            manifest=json.loads(archive.read('MANIFEST.json'));records=manifest['files']
            self.assertEqual(set(archive.namelist()),set(self.paths)|{'MANIFEST.json','REVIEW_START_HERE.md','REVIEW_CHECKLIST.json'})
            for row in records:
                content=archive.read(row['path']);self.assertEqual(len(content),row['size_bytes']);self.assertEqual(hashlib.sha256(content).hexdigest(),row['sha256'])
            expected=hashlib.sha256(json.dumps(records,sort_keys=True,separators=(',',':')).encode()).hexdigest()
            self.assertEqual(manifest['content_id'],expected);self.assertEqual(status['content_id'],expected)

    def test_city_photo_is_in_exact_review_and_container_catalogs(self):
        from securecloud.review_package import snapshot
        from scripts.container_context import expected_ignore
        root=Path(__file__).resolve().parents[1]
        asset="securecloud/static/images/workspace-city.jpg"
        files,_,_,_=snapshot(root)
        self.assertTrue(asset in files,"The dashboard city photo must be included in the selected source catalog")
        self.assertEqual(files[asset],(root/asset).read_bytes())
        for profile in ("sqlite","postgresql"):
            ignore=expected_ignore(root,profile)
            self.assertIn("!"+asset+"\n",ignore)
            self.assertNotIn("!securecloud/static/images/\n",ignore)
        for path in ("securecloud/static/images/unselected.jpg","securecloud/other.jpg"):
            with self.subTest(path=path):
                candidate=self.root/path
                candidate.parent.mkdir(parents=True,exist_ok=True)
                candidate.write_bytes(files[asset])
                self.catalog([path])
                with self.assertRaises(PackageError):describe_package(self.root)

    def test_identical_source_produces_identical_archive(self):
        identity=describe_package(self.root)['content_id']
        self.assertEqual(build_package(self.root,identity).data,build_package(self.root,identity).data)

    def test_selected_catalog_is_read_once_for_consistent_binding(self):
        from securecloud import review_package
        with patch('securecloud.review_package._read_file',wraps=review_package._read_file) as reader:
            describe_package(self.root)
        selected=[call.args[1] for call in reader.call_args_list]
        self.assertEqual(selected.count('fixtures/review-package-catalog.json'),1)
        self.assertEqual(selected.count('securecloud/example.py'),1)

    def test_changed_source_requires_new_selection(self):
        identity=describe_package(self.root)['content_id'];self.source.write_text('VALUE = "changed"\n')
        with self.assertRaises(SnapshotChanged):build_package(self.root,identity)
        self.assertNotEqual(describe_package(self.root)['content_id'],identity)

    def test_unselected_runtime_data_and_keys_are_absent(self):
        (self.root/'.local').mkdir();(self.root/'.local/demo.sqlite').write_bytes(b'PRIVATE-ACTIVE-RECORD')
        (self.root/'.env').write_text('PRIVATE-CONFIG');(self.root/'securecloud/key.pem').write_text('PRIVATE-KEY-PLACEHOLDER')
        package=build_package(self.root,describe_package(self.root)['content_id'])
        with ZipFile(io.BytesIO(package.data)) as archive:
            payload=b''.join(archive.read(name) for name in archive.namelist())
            self.assertNotIn(b'PRIVATE-ACTIVE-RECORD',payload);self.assertNotIn(b'PRIVATE-CONFIG',payload);self.assertNotIn(b'PRIVATE-KEY-PLACEHOLDER',payload)

    def test_all_review_decisions_remain_unassessed(self):
        package=build_package(self.root,describe_package(self.root)['content_id'])
        with ZipFile(io.BytesIO(package.data)) as archive:
            checklist=json.loads(archive.read('REVIEW_CHECKLIST.json'))
            self.assertIsNone(checklist['reviewer']);self.assertIsNone(checklist['reviewed_at'])
            self.assertEqual(len(checklist['decisions']),6);self.assertTrue(all(row['outcome']=='not_assessed' and not row['findings'] for row in checklist['decisions']))

    def test_catalog_path_boundaries(self):
        for value in ['../outside.py','.local/demo.sqlite','securecloud/key.pem','securecloud/.hidden.py','securecloud\\example.py','C:/outside.py']:
            with self.subTest(value=value):
                self.catalog([value])
                with self.assertRaises(PackageError):describe_package(self.root)

    def test_missing_and_linked_file_fail_without_partial_archive(self):
        self.catalog(['securecloud/missing.py'])
        with self.assertRaises(PackageError):describe_package(self.root)
        self.catalog()
        with patch.object(Path,'is_symlink',lambda path:path.name=='example.py'):
            with self.assertRaises(PackageError):describe_package(self.root)

    def test_oversized_file_and_total_selection_are_rejected(self):
        self.source.write_bytes(b'x'*(MAX_FILE_BYTES+1))
        with self.assertRaisesRegex(PackageError,'file exceeds'):describe_package(self.root)
        self.source.write_text('generated')
        with patch('securecloud.review_package.MAX_SOURCE_BYTES',1):
            with self.assertRaisesRegex(PackageError,'total size'):describe_package(self.root)

    def test_catalog_version_count_and_duplicates_are_rejected(self):
        for paths,version in [(self.paths,2),(self.paths,True),([],1),(['securecloud/example.py']*2,1),(['securecloud/x'+str(i)+'.py' for i in range(201)],1)]:
            self.catalog(paths,version)
            with self.assertRaises(PackageError):describe_package(self.root)


class PackageAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        public=cls.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        cls.settings=AccessSettings('bearer',public,'urn:securecloud:package-test','review-package-api')

    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.client=TestClient(create_app(Path(temp.name)/'demo.sqlite',access_settings=self.settings));self.addCleanup(self.client.close)

    def headers(self,role):
        now=datetime.now(timezone.utc)
        return {'Authorization':'Bearer '+jwt.encode({'sub':'generated-'+role,'roles':[role],'iss':self.settings.issuer,'aud':self.settings.audience,'iat':now,'exp':now+timedelta(minutes=5)},self.key,algorithm='RS256')}

    def test_reviewer_download_matches_announced_snapshot(self):
        headers=self.headers('reviewer');status=self.client.get('/api/review-package/status',headers=headers).json()
        self.assertTrue(status['available']);self.assertTrue(status['can_download'])
        response=self.client.post('/api/review-package',headers=headers,json={'expected_content_id':status['content_id']})
        self.assertEqual(response.status_code,200);self.assertEqual(response.headers['content-type'],'application/zip')
        self.assertEqual(response.headers['x-review-content-id'],status['content_id']);self.assertEqual(response.headers['cache-control'],'no-store')
        with ZipFile(io.BytesIO(response.content)) as archive:
            manifest=json.loads(archive.read('MANIFEST.json'));self.assertEqual(manifest['selected_files'],status['selected_files'])
            self.assertNotIn('.local/demo.sqlite3',archive.namelist());self.assertEqual(manifest['independent_review'],'not_assessed')

    def test_roles_are_enforced_on_server(self):
        self.assertEqual(self.client.get('/api/review-package/status').status_code,401)
        for role in ['viewer','analyst']:
            headers=self.headers(role);status=self.client.get('/api/review-package/status',headers=headers).json()
            self.assertFalse(status['can_download']);self.assertEqual(self.client.post('/api/review-package',headers=headers,json={'expected_content_id':status['content_id']}).status_code,403)
        headers=self.headers('admin');status=self.client.get('/api/review-package/status',headers=headers).json()
        self.assertEqual(self.client.post('/api/review-package',headers=headers,json={'expected_content_id':status['content_id']}).status_code,200)

    def test_stale_selection_and_invalid_content_id_are_rejected(self):
        headers=self.headers('reviewer')
        self.assertEqual(self.client.post('/api/review-package',headers=headers,json={'expected_content_id':'0'*64}).status_code,409)
        self.assertEqual(self.client.post('/api/review-package',headers=headers,json={'expected_content_id':'invalid'}).status_code,422)

if __name__=='__main__':unittest.main()

