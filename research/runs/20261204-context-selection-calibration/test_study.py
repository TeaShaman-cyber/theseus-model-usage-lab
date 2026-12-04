import ast
import unittest

from study import fields, imports


class ContextFeaturesTest(unittest.TestCase):
    def test_consumers_and_producers(self):
        tree = ast.parse("a['gold']; b = dict(lang='en'); c = {'id': 1}; text='noise'")
        self.assertEqual(fields(tree, constructors=False), {'gold'})
        self.assertEqual(fields(tree, constructors=True), {'gold', 'lang', 'id'})

    def test_dynamic_keys_and_expansion_are_unknown(self):
        tree = ast.parse("a[key]; b={**other}; c=dict(**other); a[3]")
        self.assertEqual(fields(tree, constructors=True), set())

    def test_shared_import_keeps_module_identity(self):
        tree = ast.parse("from crapper.languages import functions_in_file as reader\nfrom other import functions_in_file\nimport os")
        self.assertEqual(imports(tree), {'crapper.languages.functions_in_file', 'other.functions_in_file'})
