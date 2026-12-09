#ifndef M73_GEOMETRY_CONFIG_H
#define M73_GEOMETRY_CONFIG_H
#ifndef M73_ALLOW_VM
#define M73_ALLOW_VM 0
#endif
#ifndef M73_PROFILE
#define M73_PROFILE 1
#endif
#if (M73_ALLOW_VM != 0 && M73_ALLOW_VM != 1) || M73_PROFILE != M73_ALLOW_VM + 1
#error Invalid_M73_profile_permission_pair
#endif
/* Build-time only. Powered track0.120m: operator measurement2026-12-09.
 * Effective loaded-ground track is NOT calibrated. Geometry validity alone never
 * authorizes output; explicit ARM/START and all safety gates remain required.
 * Logic track0.172m remains a separate SYNTHETIC fixture.
 * KIND:0 missing,1 SYNTHETIC logic fixture,2 operator-confirmed physical config.
 * MEASURED_MASK: bit0 track,bit1 right diameter,bit2 left diameter,bit3/4 CPR.
 * Nominal CPR/diameters stay nominal unless their measured bits are set. */
#ifndef M73_GEOMETRY_KIND
#define M73_GEOMETRY_KIND (M73_ALLOW_VM ? 2u : 1u)
#endif
#ifndef M73_TRACK_M
#define M73_TRACK_M (M73_ALLOW_VM ? 0.120 : 0.172) /* PHYSICAL powered / SYNTHETIC logic */
#endif
#ifndef M73_GEOMETRY_CONFIRMED
#define M73_GEOMETRY_CONFIRMED (M73_ALLOW_VM ? 1u : 0u)
#endif
#ifndef M73_MEASURED_MASK
#define M73_MEASURED_MASK (M73_ALLOW_VM ? 1u : 0u)
#endif
#ifndef M73_GEOMETRY_REVISION
#define M73_GEOMETRY_REVISION (M73_ALLOW_VM ? 2u : 1u)
#endif
#ifndef M73_DIAMETER_RIGHT_M
#define M73_DIAMETER_RIGHT_M 0.043
#endif
#ifndef M73_DIAMETER_LEFT_M
#define M73_DIAMETER_LEFT_M 0.043
#endif
#ifndef M73_CPR_RIGHT
#define M73_CPR_RIGHT 1400u
#endif
#ifndef M73_CPR_LEFT
#define M73_CPR_LEFT 1400u
#endif
#define M73_TURN_RESERVE_MS 500.0 /* Provisional software budget,not measured startup. */
#endif
