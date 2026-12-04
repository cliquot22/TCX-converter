# convert TCX file exported from Strava for a Peloton ride into a TCX file that can
# be read by Training Peaks
# The values for Cadence, Calories, and Power need to be converted to integers.
#
# Multiple files can be selected at once. They are sorted by start time and merged
# into a single activity: each file's laps are appended (in time order) to the first
# file's activity, and trackpoint distances are offset so they keep increasing
# across files.

import io
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from tkinter import Tk, filedialog

TCD_NS = 'http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2'
NS = {'tcd': TCD_NS}
INT_TAGS = ('Cadence', 'Watts', 'Calories')


def select_files():
    filenames = filedialog.askopenfilenames(
        title='Select one or more TCX files',
        filetypes=(('tcx files', '*.tcx'), ('All files', '*.*')))
    return list(filenames)


def local_name(tag):
    return tag.rsplit('}', 1)[-1]


def register_namespaces(text):
    # Keep the original namespace prefixes so the output looks like the input
    # (otherwise ElementTree writes ns0:, ns1:, ...).
    for _, (prefix, uri) in ET.iterparse(io.StringIO(text), events=('start-ns',)):
        if uri == TCD_NS:
            ET.register_namespace('', uri)
        elif prefix and not re.match(r'ns\d+$', prefix):
            ET.register_namespace(prefix, uri)


def load_tcx(filename):
    with open(filename, 'r', encoding='utf-8') as f:
        text = f.read().strip()
    register_namespaces(text)
    return ET.ElementTree(ET.fromstring(text))


def convert_to_integers(root):
    for el in root.iter():
        if local_name(el.tag) in INT_TAGS and el.text and el.text.strip():
            el.text = str(int(float(el.text)))


def parse_time(value):
    return datetime.fromisoformat(value.strip().replace('Z', '+00:00'))


def start_time(tree):
    activity = tree.getroot().find('tcd:Activities/tcd:Activity', NS)
    lap = activity.find('tcd:Lap', NS)
    if lap is not None and lap.get('StartTime'):
        return parse_time(lap.get('StartTime'))
    return parse_time(activity.find('tcd:Id', NS).text)


def max_trackpoint_distance(laps):
    distance = None
    for lap in laps:
        for d in lap.iterfind('tcd:Track/tcd:Trackpoint/tcd:DistanceMeters', NS):
            value = float(d.text)
            distance = value if distance is None else max(distance, value)
    return distance


def offset_trackpoint_distances(laps, offset):
    for lap in laps:
        for d in lap.iterfind('tcd:Track/tcd:Trackpoint/tcd:DistanceMeters', NS):
            d.text = f'{float(d.text) + offset:.2f}'


def merge_trees(trees):
    trees = sorted(trees, key=start_time)
    base = trees[0]
    activity = base.getroot().find('tcd:Activities/tcd:Activity', NS)
    base_laps = activity.findall('tcd:Lap', NS)
    # Laps must come before Notes/Training/Creator, so insert after the last lap
    insert_at = list(activity).index(base_laps[-1]) + 1
    distance_so_far = max_trackpoint_distance(base_laps) or 0.0

    for tree in trees[1:]:
        other = tree.getroot().find('tcd:Activities/tcd:Activity', NS)
        laps = other.findall('tcd:Lap', NS)
        last_distance = max_trackpoint_distance(laps)
        if last_distance is not None:
            offset_trackpoint_distances(laps, distance_so_far)
            distance_so_far += last_distance
        for lap in laps:
            activity.insert(insert_at, lap)
            insert_at += 1

    return base


def total_minutes(tree):
    # Sum of all laps' moving time (gaps between files are not counted)
    seconds = sum(float(t.text) for t in tree.getroot().iterfind(
        'tcd:Activities/tcd:Activity/tcd:Lap/tcd:TotalTimeSeconds', NS))
    return round(seconds / 60)


def write_tcx(tree, filename):
    if os.path.exists(filename):
        os.remove(filename)
    tree.write(filename, encoding='UTF-8', xml_declaration=True)


def app():
    root = Tk()
    root.withdraw()

    fileNames = select_files()
    if not fileNames:
        print('No file')
        return

    trees = [load_tcx(name) for name in fileNames]
    for tree in trees:
        convert_to_integers(tree.getroot())

    if len(trees) == 1:
        output = fileNames[0][:-4] + '-mod.tcx'
        write_tcx(trees[0], output)
    else:
        merged = merge_trees(trees)
        first = sorted(zip(trees, fileNames), key=lambda p: start_time(p[0]))[0][1]
        output = filedialog.asksaveasfilename(
            title='Save merged TCX file',
            initialdir=os.path.dirname(first),
            initialfile=f'{total_minutes(merged)}min_ride_merged.tcx',
            defaultextension='.tcx',
            filetypes=(('tcx files', '*.tcx'), ('All files', '*.*')))
        if not output:
            print('Not saved')
            return
        write_tcx(merged, output)
        print(f'Merged {len(fileNames)} files')

    print(f'Done: {output}')


if __name__ == '__main__':
    app()
