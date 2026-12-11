from unittest import TestCase
from unittest.mock import create_autospec

from pymongo.collection import Collection

from djongo.base import DjongoClient
from djongo.cursor import Cursor


class NestedInQueryTests(TestCase):
    def test_select_distinct_in_subquery(self):
        entries = create_autospec(Collection, instance=True)
        db = {'entries': entries}
        cursor = Cursor(None, db, DjongoClient(db))

        cursor.execute(
            'SELECT "entries"."author_id" FROM "entries" '
            'WHERE "entries"."author_id" IN '
            '(SELECT DISTINCT U0."id" FROM "authors" U0)'
        )
        cursor.fetchall()

        entries.aggregate.assert_called_once_with([
            {'$lookup': {
                'from': 'authors',
                'pipeline': [
                    {'$group': {'_id': {'id': '$id'}}},
                    {'$replaceRoot': {'newRoot': '$_id'}},
                ],
                'as': '_nested_in',
            }},
            {'$addFields': {'_nested_in': {'$map': {
                'input': '$_nested_in',
                'as': 'lookup_result',
                'in': '$$lookup_result.id',
            }}}},
            {'$match': {'$expr': {'$in': ['$author_id', '$_nested_in']}}},
            {'$project': {'author_id': True}},
        ])
