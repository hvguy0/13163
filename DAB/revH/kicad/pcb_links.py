#!/usr/bin/env python3
"""Post-route correction of the load-current links in the start-circuit strip of the power board.

pcb_main.py gives every short high-current net one plane on L2 over the extent of its pads.  In the strip below the
Q1 rows three 50 A nets of the start branch overlap (ST_F, ST_K, ST_H) and the smaller plane wins, which left
ST_H (sensor U12 to terminal J22) and ST_K (relay K1 to sensor U12) in separate pieces.  This step, run once on the
routed board, moves two of them to layers that carry nothing essential there:

  ST_H   L4, the whole strip from U12 to J22 (the VHV plane keeps L5 in the strip)
  ST_K   L3 from the capacitor/terminal group (C74, J23) past U12 to K1 (VLV has no load there, only a sense tap)
  IL_SA  signal tracks the autorouter laid on L2 through the neck of the plane are taken up (pcb_patch.py lays them again)

It also takes up three autorouter tracks that pass a leaded power pad at 0.22 mm on an inner layer (rule 0.5 mm).
Coordinates are board (KiCad) millimetres.  Run pcb_patch.py afterwards.
"""
import os
import subprocess
import sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.environ.get("PATCH_PCB", os.path.join(HERE, "sst10kva", "sst10kva.kicad_pcb"))
MM = pcbnew.FromMM
STRIP = (123.5, 409.5, 312.0, 432.5)                         # x0, y0, x1, y1
NEW = (("ST_H", "In3.Cu", STRIP), ("ST_K", "In2.Cu", (76.5, 398.0, 168.0, 432.5)), ("ST_K", "In2.Cu", (76.5, 428.0, 100.0, 446.0)))
RETARGET = ("ST_H", "In1.Cu", (117.0, 408.0, 146.0, 436.0), "ST_K")          # zones of this net wholly inside the box change net
NECK = ("In1.Cu", (255.0, 419.0, 283.0, 433.5))              # no signal track of another net here
BAD = (("AIN_Q2A", "In2.Cu", 176.73, 376.32), ("AIN_QB", "In2.Cu", 150.73, 258.29), ("DESA_QB", "In3.Cu", 150.73, 247.04))


def main():
    board = pcbnew.LoadBoard(PCB)
    zones = list(board.Zones())
    lid = {board.GetLayerName(l): l for l in board.GetEnabledLayers().CuStack()}
    std = {board.GetStandardLayerName(l): l for l in board.GetEnabledLayers().CuStack()}
    nets = board.GetNetsByName()
    done = [z for z in zones if not z.GetIsRuleArea() and z.GetZoneName() == "link_fix"]
    if done:
        sys.exit("pcb_links.py has already been applied to this board")
    net, lay, box, to = RETARGET
    for z in zones:
        bb = z.GetBoundingBox()
        if (not z.GetIsRuleArea() and z.GetNetname() == net and z.GetLayer() == std[lay] and pcbnew.ToMM(bb.GetLeft()) >= box[0] and pcbnew.ToMM(bb.GetRight()) <= box[2]
                and pcbnew.ToMM(bb.GetTop()) >= box[1] and pcbnew.ToMM(bb.GetBottom()) <= box[3]):
            z.SetNet(nets[to].__deref__() if hasattr(nets[to], "__deref__") else nets[to])
            print(f"  L2 plane piece round U12: {net} -> {to}")
    top = max(z.GetAssignedPriority() for z in zones if not z.GetIsRuleArea())
    for net, lay, (x0, y0, x1, y1) in NEW:
        z = pcbnew.ZONE(board)
        z.SetLayer(std[lay])
        z.SetNet(nets[net])
        o = z.Outline()
        o.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            o.Append(MM(x), MM(y))
        z.SetAssignedPriority(top + 1)
        z.SetLocalClearance(MM(1.5))
        z.SetMinThickness(MM(0.3))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetZoneName("link_fix")
        board.Add(z)
        print(f"  new plane {net} on {board.GetLayerName(std[lay])}: {x1 - x0:.0f} x {y1 - y0:.0f} mm")
    # tracks in the way
    kill = []
    for t in board.GetTracks():
        n = t.GetNetname()
        a, b = t.GetStart(), t.GetEnd()
        ax, ay, bx, by = (pcbnew.ToMM(v) for v in (a.x, a.y, b.x, b.y))
        if t.Type() == pcbnew.PCB_TRACE_T:
            lay, (x0, y0, x1, y1) = NECK
            if t.GetLayer() == std[lay] and not t.IsLocked() and n != "IL_SA" and x0 <= min(ax, bx) and max(ax, bx) <= x1 and y0 <= min(ay, by) and max(ay, by) <= y1:
                kill.append(t)
            for bn, bl, px, py in BAD:
                if n == bn and t.GetLayer() == std[bl] and t.HitTest(pcbnew.VECTOR2I(MM(px), MM(py)), MM(0.3)):
                    kill.append(t)
    by = {}
    for t in kill:
        k = (t.GetNetname(), board.GetLayerName(t.GetLayer()))
        by[k] = by.get(k, 0.0) + pcbnew.ToMM(t.GetLength())
        board.Remove(t)
    for (n, l), mm in sorted(by.items()):
        print(f"  taken up: {n} on {l}, {mm:.1f} mm")
    pcbnew.SaveBoard(PCB, board)
    code = "import pcbnew,sys\nb=pcbnew.LoadBoard(sys.argv[1])\npcbnew.ZONE_FILLER(b).Fill(b.Zones())\npcbnew.SaveBoard(sys.argv[1],b)\n"
    subprocess.run([sys.executable, "-c", code, PCB], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("planes re-poured; run pcb_patch.py main")


if __name__ == "__main__":
    main()
