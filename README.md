# TCX-converter

Converts TCX files exported from Strava (e.g. Peloton rides) into a format Training Peaks can read, by rounding Cadence, Watts, and Calories down to whole numbers.

You can also select several back-to-back rides to merge into one activity. They're sorted by start time, each ride becomes its own lap, and distance carries on from one ride to the next.

## Usage

```
python TCX-converter.py
```

Pick one or more `.tcx` files in the dialog.

- **One file:** saved as `<name>-mod.tcx` next to the original.
- **Several files:** you're asked where to save, with `<total minutes>min_ride_merged.tcx` suggested.

Requires Python 3.7+ (standard library only).
