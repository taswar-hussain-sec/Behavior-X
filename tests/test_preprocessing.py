from io import BytesIO
from unittest import TestCase
from ml.preprocessing.preprocess_dataset import HEADER, parse, pilot_ids
from ml.preprocessing.create_splits import assign
from ml.preprocessing.validate_processed import check_user


def event(key,down,up,sid=9,owner=1,letter=b""):
    return b"\t".join([str(owner).encode(),str(sid).encode(),b"",b"",str(key).encode(),
                       str(down).encode(),str(up).encode(),letter,b"65"])


def run(*lines):
    data = b"\n".join([b"\t".join(HEADER),*lines])
    rows,r = parse(1,BytesIO(data))
    check_user(r,rows,BytesIO(data))
    return rows,r


class TestLogs(TestCase):
    def test_invalid(self):
        _,r = run(b"x",event(1,2,1),event(2,"",4),event(3,"x",5),event(4,1,2,owner=3))
        self.assertEqual(r["excluded"],5)

    def test_duplicates(self):
        _,r = run(event(1,1,2),event(1,1,2),event(1,2,3))
        self.assertEqual((r["duplicate"],r["conflicting_id"]),(1,1))

    def test_order(self):
        rows,r = run(event(1,4,6),event(2,2,4),event(3,2,2),event(4,7,9,1),event(5,10,10,1))
        self.assertEqual([x[2] for x in rows],[2,3,1,4,5])
        self.assertEqual((r["tied_press"],r["zero_hold"],r["rollover"],r["section_id_inversions"]),(1,2,1,1))

    def test_gap(self):
        _,r = run(event(1,1,3000),b"x",event(3,2500,2600,letter=b"\xff"))
        self.assertEqual([r[k] for k in ("encoding","gap_before","missing_letter","long_pause","long_hold")],[1]*5)

    def test_empty(self):
        self.assertEqual(run()[1]["empty_file"],1)
        self.assertEqual(run(event(1,1,2))[1]["singleton"],1)

    def test_splits(self):
        self.assertEqual(assign(range(100),[99]),assign(range(99,-1,-1),[99]))
        self.assertEqual(assign(range(100),[99])[99],0)
        with self.assertRaises(ValueError):
            assign([1,1],[])

    def test_ambiguous_sections_and_boundaries(self):
        rows,r = run(event(1,1,100),event(2,2,3),event(3,5,7,1),event(4,6,8,1))
        self.assertEqual(r["ambiguous_section"],2)
        self.assertFalse(rows[2][8] & (32|128))
        self.assertEqual([row[-1] for row in rows],[1,1,2,2])

    def test_corrupted_event_fails_audit(self):
        data = b"\n".join([b"\t".join(HEADER),event(1,1,2)])
        rows,r = parse(1,BytesIO(data))
        with self.assertRaises(ValueError):
            check_user(r,[(2,)+rows[0][1:]],BytesIO(data))

    def test_empty_stream(self):
        self.assertEqual(parse(1,BytesIO())[1]["eligible"],0)

    def test_numeric_limits(self):
        _,r = run(event(1,0,2),event(2,1,2**63),event(3,-5,8))
        self.assertEqual(r["invalid_numeric"],3)
