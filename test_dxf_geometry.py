import math
import unittest
from types import SimpleNamespace
from contextlib import redirect_stderr
from io import StringIO

import ezdxf
import cad2swmm
import cad2epanet
from dxfnet import build_links, nearest_node, layer_match, assign_diameters


class Geometry(unittest.TestCase):
    def links(self, legacy, bulge, closed=False):
        doc = ezdxf.new()
        msp = doc.modelspace()
        data = [(0, 0, bulge), (10, 0, 0), (10, 10, 0)]
        if legacy:
            line = msp.add_polyline2d(data, format="xyb", close=closed)
        else:
            line = msp.add_lwpolyline(data, format="xyb", close=closed)
        line.dxf.layer = "PIPE"
        nodes = [SimpleNamespace(x=x, y=y, name=str(i)) for i, (x,y,_) in enumerate(data)]
        warnings = []
        links = build_links(msp, ["PIPE"], nodes, None, 0, 0.001, "P", warnings)
        self.assertFalse(warnings)
        return links

    def test_closed(self):
        for legacy in (True, False):
            links = self.links(legacy, 0, True)
            self.assertEqual(len(links), 3)
            self.assertAlmostEqual(links[-1].length, math.sqrt(200) / 1000)

    def test_semicircles(self):
        for legacy in (True, False):
            for sign in (1, -1):
                links = self.links(legacy, sign)
                self.assertEqual(len(links), 2)
                arc = links[0]
                self.assertAlmostEqual(arc.length, math.pi * .005)
                self.assertEqual(arc.mid, (5, -5 * sign))
                assign_diameters([arc], [(5,0,"DN100"), (5,-5*sign,"DN300")], .001, .5, [])
                self.assertAlmostEqual(arc.diameter, .3)

    def test_boundary(self):
        n = SimpleNamespace(x=3, y=4)
        self.assertIs(nearest_node([n], (0, 0), 5), n)
        self.assertIsNone(nearest_node([n], (0, 0), 4.99))

    def test_layers(self):
        self.assertFalse(layer_match("WALL", ["PIPE"," "]))
        self.assertTrue(layer_match("A-PIPE", [" PIPE "]))

    def test_invalid_units(self):
        for mod in (cad2swmm, cad2epanet):
            for arg, val in [("--scale","0"),("--scale","nan"),("--snap","-1"),("--snap","inf")]:
                with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
                    mod.main(["unused.dxf", arg, val])
                self.assertEqual(error.exception.code, 2)
