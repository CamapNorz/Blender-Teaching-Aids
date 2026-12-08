"""English copy for optional briefs, shortcut help, and manual assessment checks."""

BRIEFS = {
    "BEGINNER": (
        "Same shelf, a tighter space",
        "Reuse your wall shelf. The new location is 15% narrower, and the shelf needs to hold a different item. Pick something that can still fit but needs a different opening or depth, then revise the shelf.",
        "Keep the original. The new width must be no more than 85% of the original. Give the shelf thickness, keep the back connected to it, and leave room to place and remove the item from above. This is a shape exercise, not a load-bearing or installation design.",
        "Record both shelf widths and the new item’s dimensions. Keep a pair of matching screenshots. Write one sentence about what you changed first and why.",
        "Compare the side profiles and use Top view to check access. If the width passes but the item is hard to reach, rethink the depth or opening rather than hiding the obstruction outside the screenshot.",
    ),
    "GAME": (
        "Same prop, a tighter triangle budget",
        "Keep a low-poly prop you modeled. It will now be placed repeatedly at a greater distance. Deliver a simpler version with a recognizable silhouette.",
        "Keep the editable source. The new version must use no more than 500 triangles, keep the same proportions and bottom origin, and have usable UVs. If the original already has fewer than 500 triangles, cut unnecessary geometry only if the silhouette can hold up.",
        "Record both triangle counts and keep matched Front and Right views. If you deliver GLB, reimport it into a fresh file and capture the scale and orientation. If you did not reimport it, record that as unverified.",
        "Compare the silhouettes from a distance for features that identify the prop. Check the UVs and material up close, and compare dimensions and orientation with the source. Reopening in Blender is not a test in the target game engine.",
    ),
    "PRINT": (
        "Same pin, a looser hole",
        "Reuse the same practice pin. Make a second plate with a looser through-hole, and keep the original snug-fit plate for comparison.",
        "Increase the difference between the hole diameter and the pin diameter by 0.20 mm. Keep the insertion axis and hole depth, and check the full path for tight spots or obstructions. This is a dimensional exercise, not a universal printer setting.",
        "Record the pin diameter, each hole’s narrowest diameter, the diametric clearance, and the per-side clearance (all in mm). Record a separate physical result only if you printed and tried the parts.",
        "With the centers aligned, 0.20 mm more diametric clearance means 0.10 mm more per side. Measure the narrowest part of the full channel, not just the entrance. The digital dimensions do not guarantee a physical fit.",
    ),
    "PROCEDURAL": (
        "Same node setup, a new surface and a clear strip",
        "Reuse your surface markers on a new support surface that bends in a different direction. Keep a strip down the middle clear. The markers must still sit against the surface and face outward.",
        "Use the same editable node setup at both low and high density. The clear strip and marker orientation must hold in both cases. Do not reposition every marker by hand.",
        "Capture matched low- and high-density views. Mark the clear strip and two markers on slopes. Record the input settings, output counts, and why you changed one part of the setup.",
        "Changing density should change the marker count in the allowed area while the clear strip stays empty. Inspect from the side for floating or intersecting markers and compare their alignment on two slopes.",
    ),
}

TOPICS = {
    "SEARCH": (
        "Menu Search",
        "Place the pointer over the 3D Viewport and check whether you are in Object Mode or Edit Mode.",
        "If a command is missing, check the active editor and mode.",
        "Press F3 to open Menu Search. Some laptops require Fn + F3.",
        "In the main menu, choose Edit → Menu Search.",
        "If the command is missing, return to the 3D Viewport and switch to the mode the lesson asks for. English search terms assume Blender’s English interface; use the equivalent menu in other languages.",
    ),
    "SELECT": (
        "Vertex, Edge, and Face Select",
        "Select a mesh and press Tab to enter Edit Mode.",
        "If 1 / 2 / 3 change the view, use the Vertex, Edge, and Face Select icons instead.",
        "Use 1 / 2 / 3 on the main keyboard row, not on the numpad.",
        "At the left of the 3D Viewport header, next to Edit Mode, the three icons are Vertex Select, Edge Select, and Face Select.",
        "Emulate Numpad can turn the number row into view shortcuts. You do not need to change preferences; click the relevant selection-mode icon, then click the element to select it.",
    ),
    "VIEW": (
        "Viewpoint Without a Numpad",
        "Use the 3D Viewport. Both Object Mode and Edit Mode can change the view.",
        "Choose a direction under View → Viewpoint in the 3D Viewport header.",
        "Numpad 1 is Front, 3 is Right, and 7 is Top. The main number row normally changes selection mode in Mesh Edit Mode.",
        "In the 3D Viewport header, choose View → Viewpoint → Front, Right, Left, or Top.",
        "Changing the view does not rotate the object. To select its top face, switch to Face Select and click the face.",
    ),
    "TRANSFORM": (
        "Move, Rotate, and Scale",
        "Decide whether you are transforming the whole object or selected mesh elements in Edit Mode.",
        "Press sequences such as S → Z → 0.5 one key at a time, not together.",
        "G moves, R rotates, and S scales. Then press X, Y, or Z, enter a value, and confirm with Enter. With Global orientation, pressing the same axis twice (such as G → X → X) uses the object’s local axis.",
        "Choose Object or Mesh → Transform → Move, Rotate, or Scale. For exact object values, use N → Item.",
        "Press Esc before confirming or Ctrl + Z afterward. If the direction is wrong, check Global versus Local in the Transform Orientation menu in the viewport header.",
    ),
    "LOOP": (
        "Loop Cut and Slide",
        "In Mesh Edit Mode, move the pointer near an edge that the loop should cross.",
        "In Edit Mode, you can also choose Edge → Loop Cut and Slide.",
        "Ctrl + R previews the cut. Left-click to create the cut and start sliding it. Right-click now cancels only the slide, leaving the new loop centered.",
        "Use Edge → Loop Cut and Slide, or search for Loop Cut and Slide with F3 in the 3D Viewport.",
        "Esc cancels an unconfirmed preview. Use Ctrl + Z if you already made a bad cut. For a horizontal loop, point near a vertical edge. View → Viewpoint → Front can help, but Front view is optional.",
    ),
    "NORMALS": (
        "Repair Face Normals",
        "In Mesh Edit Mode, select the faces to repair. Press A to select the entire mesh.",
        "Instead of Shift + N, use Mesh → Normals → Recalculate Outside.",
        "Shift + N recalculates normals outward. Alt + N opens the Normals menu without choosing an operation.",
        "Choose Mesh → Normals → Recalculate Outside, or search for that command with F3.",
        "Check that you are in Edit Mode, did not choose Recalculate Inside, and selected every face you meant to fix. For color feedback, use Viewport Overlays → Geometry → Face Orientation.",
    ),
    "UNDO": (
        "Cancel and Undo",
        "Place the pointer over the editor you were using. Finish editing any text field first.",
        "Press Esc before confirming. Use Ctrl + Z or Edit → Undo after confirming.",
        "Esc cancels the active transformation. Ctrl + Z undoes a confirmed operation.",
        "Use Edit → Undo in the main menu. The coach’s Previous Step and Reset Lesson do not undo mesh edits.",
        "Previous Step and Reset Lesson change lesson state only. If you are unsure whether you confirmed an operation, look for active transform values in the 3D Viewport.",
    ),
}

SELF_CHECK = {
    "organizer_form": (
        "Do the sketch, openings, and divider suit the items you chose?",
        "Keep a sketch, your method, and one revision if useful. Next: UVs and delivery for the organizer.",
    ),
    "organizer_delivery": (
        "Save a delivery copy and reopen it. Inspect checker stretching, dimensions, and naming yourself.",
        "You can keep a screenshot of the delivered file and a note on one fix. Do not record a round-trip as verified unless you reopened it.",
    ),
    "transfer_shelf": (
        "Inspect the L shape from the side and check that your item fits. This does not verify load capacity.",
        "You can keep a side-view sketch, your choice of method, and one before-and-after fix.",
    ),
    "desktop_controller": (
        "Save a .blend and Append the collection into a blank file. Check the outline, materials, and how clearly the buttons read.",
        "You can keep a screenshot after reopening and a note on one fix. The coach has not checked the file.",
    ),
}
