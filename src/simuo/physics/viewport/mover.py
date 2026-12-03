"""Move gizmo world-space math for the SimuO 3D editor.

This module tracks where the move gizmo is anchored in world space (the
object's bounding-box center, or a user-chosen corner) and drags the object
along a single world axis while one of the gizmo's screen-space arrows
(built by rendering.manipulation.MoveGizmo) is held.
"""

import glm
import math

from simuo.rendering.picking import object_matrix

# Per-axis (name, world direction, base color) used to place and color each
# arrow drawn by rendering.manipulation.MoveGizmo.
AXES = [
    ("x", glm.vec3(1, 0, 0), (0.85, 0.15, 0.15)),  # red
    ("y", glm.vec3(0, 1, 0), (0.15, 0.80, 0.15)),  # green
    ("z", glm.vec3(0, 0, 1), (0.15, 0.35, 0.90)),  # blue
]

# Lookup from axis name back to its direction, used once an axis has already
# been identified by name (the handle returned by MoveGizmo.hit) and a drag
# needs the actual direction vector to move along.
AXES_BY_NAME = {name: direction for name, direction, _color in AXES}

# All 8 combinations of (min, max) per axis, as -1/1 signs picking localMin
# or localMax respectively. Shared by Mover.world_center() (origin override)
# and by the origin-picker UI (which corner the user clicked).
CORNER_SIGNS = [(sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]


def object_center(scene_object):
    """The object's bounding-box center in world space, following its rotation.

    Unlike Mover.world_center(), this always ignores any user-chosen move
    gizmo origin (SceneObject.origin_corner) — used by things that must pivot
    on the object's actual geometric center regardless of where the move
    gizmo happens to be anchored, such as the rotate gizmo.

    Args:
        scene_object: SceneObject whose cached mesh bounds to use.

    Returns:
        glm.vec3: World-space center, or the raw position if the mesh's
        bounds aren't loaded yet.
    """
    if scene_object.localMin is None:
        return glm.vec3(*scene_object.position)
    local_center = (glm.vec3(*scene_object.localMin) + glm.vec3(*scene_object.localMax)) * 0.5
    return glm.vec3(object_matrix(scene_object) * glm.vec4(*local_center, 1.0))


def world_corners(scene_object):
    """The 8 bounding-box corners of a scene object, in world space right now.

    Recomputed from the object's live position/rotation/scale every call (via
    the same object_matrix() used for rendering and picking), so the corners
    stay on the mesh's actual corners as the object rotates.

    Args:
        scene_object: SceneObject whose cached mesh bounds to use.

    Returns:
        list[tuple[tuple[int, int, int], glm.vec3]]: (signs, world_point)
        pairs, one per corner. Empty if the object has no mesh bounds yet.
    """
    if scene_object.localMin is None:
        return []

    local_min = glm.vec3(*scene_object.localMin)
    local_max = glm.vec3(*scene_object.localMax)
    model = object_matrix(scene_object)

    corners = []
    for signs in CORNER_SIGNS:
        local_point = glm.vec3(*(
            local_min[i] if signs[i] < 0 else local_max[i] for i in range(3)
        ))
        corners.append((signs, glm.vec3(model * glm.vec4(*local_point, 1.0))))
    return corners


def _ring_points(center_point, right, up, radius, segments):
    """Generate `segments` points evenly spaced around a circle.

    Args:
        center_point: World-space center of the circle.
        right: Unit vector spanning one axis of the circle's plane.
        up: Unit vector spanning the other axis of the circle's plane.
        radius: Circle radius.
        segments: Number of points to place around the circle.

    Returns:
        list[glm.vec3]: Points around the circle, in order.
    """
    points = []
    for i in range(segments):
        angle = 2 * math.pi * i / segments
        offset = right * math.cos(angle) * radius + up * math.sin(angle) * radius
        points.append(center_point + offset)
    return points


def closest_point_on_line_t(line_point, line_dir, ray_origin, ray_dir):
    """Where along an infinite line a ray passes closest to it.

    No clamping is needed, since the object is allowed to slide past
    wherever the visible arrow currently happens to end. Used to project
    mouse movement onto a fixed drag axis.

    Args:
        line_point: A point the line passes through.
        line_dir: The line's direction (expected to already be a unit vector).
        ray_origin: Ray starting point.
        ray_dir: Ray direction.

    Returns:
        float: The line parameter `t` such that `line_point + line_dir * t`
        is the closest point on the line to the ray.
    """
    d1 = ray_dir
    d2 = line_dir
    r = ray_origin - line_point

    a = glm.dot(d1, d1)
    b = glm.dot(d1, d2)
    e = glm.dot(d2, d2)
    c = glm.dot(d1, r)
    f = glm.dot(d2, r)

    denom = a * e - b * b
    if abs(denom) < 1e-8:
        return 0.0

    s = (b * f - c * e) / denom
    return (b * s + f) / e


class Mover:
    """Tracks the move gizmo's world-space anchor and drag state for one
    selected SceneObject.

    Where the gizmo is anchored follows the object's current
    position/rotation/scale and its mesh's cached bounding box live, so it
    stays attached to the object instead of a fixed snapshot. The actual
    arrows (screen-space handles, hit-testing) are built and owned by
    rendering.manipulation.MoveGizmo, which wraps a Mover; this class only
    owns the anchor point and the drag state used to translate the object
    along a single world axis once an arrow has been grabbed.
    """

    def __init__(self, scene_object):
        """Create a gizmo attached to the given object.

        Args:
            scene_object: SceneObject the gizmo surrounds and will move.
        """
        self.scene_object = scene_object
        self.dragging_axis = None

    def world_center(self):
        """Where the gizmo is anchored in world space right now.

        Normally the object's bounding-box middle, but a user-chosen corner
        (SceneObject.origin_corner) overrides that if set. Either way, the
        anchor point is transformed through the object's current rotation
        (and scale), so it stays on the actual corner/center of the rotated
        mesh rather than a stale, unrotated position.
        """
        obj = self.scene_object

        if obj.localMin is None:
            # No mesh bounds yet (e.g. mesh still loading) — fall back to the
            # object's raw position so the gizmo doesn't crash.
            return glm.vec3(*obj.position)

        if obj.origin_corner is None:
            return object_center(obj)

        signs = obj.origin_corner
        local_point = glm.vec3(*(
            obj.localMin[i] if signs[i] < 0 else obj.localMax[i] for i in range(3)
        ))
        return glm.vec3(object_matrix(obj) * glm.vec4(*local_point, 1.0))

    def begin_drag(self, axis_name, ray_origin, ray_direction):
        """Start dragging the object along one axis.

        Freezes the object's current position and the gizmo's current
        center so later drag_position() calls have a fixed reference to
        measure movement against, instead of chasing the object as it moves.

        Args:
            axis_name: Name of the axis being dragged (as returned by MoveGizmo.hit).
            ray_origin: Current mouse ray origin.
            ray_direction: Current mouse ray direction.
        """
        self.dragging_axis = axis_name
        self._drag_axis_dir = AXES_BY_NAME[axis_name]
        self._drag_anchor = self.world_center()
        self._drag_start_position = list(self.scene_object.position)
        self._drag_t0 = closest_point_on_line_t(self._drag_anchor, self._drag_axis_dir, ray_origin, ray_direction)

    def drag_position(self, ray_origin, ray_direction):
        """Calculate the next position so callers can preview or apply it."""
        t = closest_point_on_line_t(self._drag_anchor, self._drag_axis_dir, ray_origin, ray_direction)
        axis = "xyz".index(self.dragging_axis)
        position = self._drag_start_position.copy()
        position[axis] += t - self._drag_t0
        return position
