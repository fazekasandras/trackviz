# example_scripts.py
"""
Example Scripts for TrackViz CLI

Various automation and batch operation examples.
"""

# ============================================================
# BASIC WORKFLOW
# ============================================================

SCRIPT_BASIC_WORKFLOW = """
# Basic TrackViz workflow

# 1. Load a track
track.load examples/test.it

# 2. Show what we have
track.list
segment.list

# 3. Select working channel
channel.select 0

# 4. Set filter to instrument 1
filter.set Instrument 1

# 5. List and select first segment
segment.list
segment.select 1

# 6. Normalize time values
segment.normalize

# 7. Show final state
state.show
"""

# ============================================================
# MULTI-CHANNEL SETUP
# ============================================================

SCRIPT_MULTICHANNEL = """
# Setup multiple channels with different filters

# Load track
track.load examples/complex.it

# Channel 0: Bass (Instrument 1)
channel.select 0
filter.set Instrument 1
preset.apply bass_envelope

# Channel 1: Lead (Instrument 2)
channel.select 1
filter.set Instrument 2
preset.apply lead_envelope

# Channel 2: Pad (Instrument 3)
channel.select 2
filter.set Instrument 3
preset.apply pad_envelope

# Review all segments
segment.list
"""

# ============================================================
# BATCH SEGMENT CREATION
# ============================================================

SCRIPT_BATCH_SEGMENTS = """
# Create multiple segments from presets

# Load base track
track.load examples/track.it

# Create volume envelopes for first 4 instruments
filter.set Instrument 1
preset.apply volume_fade_in

filter.set Instrument 2
preset.apply volume_fade_out

filter.set Instrument 3
preset.apply volume_sustain

filter.set Instrument 4
preset.apply volume_pulse

# List all created segments
segment.list
"""

# ============================================================
# SEGMENT EDITING
# ============================================================

SCRIPT_SEGMENT_EDIT = """
# Edit segment points

# Select segment
segment.select 1

# Add points at specific times
segment.add_point 0 0.0 linear
segment.add_point 500 1.0 linear
segment.add_point 1000 0.5 ease
segment.add_point 1500 1.0 linear
segment.add_point 2000 0.0 linear

# Normalize
segment.normalize

# Show result
state.show
"""

# ============================================================
# SCRIPT WITH VARIABLES
# ============================================================

SCRIPT_WITH_VARIABLES = """
# Script with variables

# Configuration
$track_path = examples/test.it
$main_channel = 0
$target_instrument = 1
$preset_name = volume_envelope

# Load track
track.load $track_path

# Setup channel and filter
channel.select $main_channel
filter.set Instrument $target_instrument

# Apply preset
preset.apply $preset_name

# Show results
segment.list
state.show
"""

# ============================================================
# COMPARISON WORKFLOW
# ============================================================

SCRIPT_COMPARISON = """
# Compare two different presets

# Load track
track.load examples/test.it

# Setup base filter
channel.select 0 1
filter.set Instrument 1

# Apply first preset
preset.apply preset_a
segment.select 1
# User can now review in GUI

# Apply second preset
preset.apply preset_b
segment.select 2
# User can now compare in GUI

# List both for comparison
segment.list
"""

# ============================================================
# EXPORT PREPARATION
# ============================================================

SCRIPT_EXPORT_PREP = """
# Prepare track for export

# Load track
track.load final_mix.it

# Normalize all segments
segment.list

# Assuming we have segments 1-5
segment.select 1
segment.normalize

segment.select 2
segment.normalize

segment.select 3
segment.normalize

segment.select 4
segment.normalize

segment.select 5
segment.normalize

# Final check
state.show
segment.list
"""

# ============================================================
# QUICK PRESET TEST
# ============================================================

SCRIPT_PRESET_TEST = """
# Quick test all presets on a channel

# Setup
track.load examples/test.it
channel.select 0
filter.set Note C-4

# Test each preset
preset.list

preset.apply fadeIn
preset.apply fadeOut
preset.apply pulse
preset.apply smooth
preset.apply sharp

# List created segments
segment.list
"""

# ============================================================
# DEBUGGING WORKFLOW
# ============================================================

SCRIPT_DEBUG = """
# Debug workflow - check state at each step

# Initial state
state.show

# Load track
track.load test.it
state.show

# Select channel
channel.select 0
state.show

# Set filter
filter.set Instrument 1
state.show

# Create segment
preset.apply test_preset
state.show

# Final check
segment.list
"""

# ============================================================
# SAVE SCRIPTS TO FILES
# ============================================================

def save_example_scripts():
    """Save all example scripts to files"""
    import os
    
    os.makedirs("scripts", exist_ok=True)
    
    scripts = {
        "basic_workflow.tvs": SCRIPT_BASIC_WORKFLOW,
        "multichannel.tvs": SCRIPT_MULTICHANNEL,
        "batch_segments.tvs": SCRIPT_BATCH_SEGMENTS,
        "segment_edit.tvs": SCRIPT_SEGMENT_EDIT,
        "with_variables.tvs": SCRIPT_WITH_VARIABLES,
        "comparison.tvs": SCRIPT_COMPARISON,
        "export_prep.tvs": SCRIPT_EXPORT_PREP,
        "preset_test.tvs": SCRIPT_PRESET_TEST,
        "debug.tvs": SCRIPT_DEBUG,
    }
    
    for filename, content in scripts.items():
        path = os.path.join("scripts", filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content.strip() + "\n")
        print(f"Created: {path}")
    
    # Create README
    readme = """# TrackViz Scripts

Example scripts for automation and batch operations.

## Running Scripts

### From command line:
```bash
python main_v2.py --script scripts/basic_workflow.tvs
```

### From GUI:
1. Open Script panel
2. Load script file
3. Click Run

### From CLI mode:
```
trackviz> run scripts/basic_workflow.tvs
```

## Available Scripts

- **basic_workflow.tvs** - Complete basic workflow from load to normalize
- **multichannel.tvs** - Setup multiple channels with different filters
- **batch_segments.tvs** - Create multiple segments in batch
- **segment_edit.tvs** - Manual segment point editing
- **with_variables.tvs** - Example using variables
- **comparison.tvs** - Compare different presets
- **export_prep.tvs** - Prepare all segments for export
- **preset_test.tvs** - Test all presets quickly
- **debug.tvs** - Debug workflow with state checks

## Script Syntax

### Comments
```bash
# This is a comment
```

### Variables
```bash
$var = value
track.load $var
```

### Commands
```bash
command_name arg1 arg2 arg3
```

See ARCHITECTURE.md for full command reference.
"""
    
    with open("scripts/README.md", "w", encoding="utf-8") as f:
        f.write(readme)
    
    print("Created: scripts/README.md")
    print("\nAll example scripts created successfully!")


if __name__ == "__main__":
    save_example_scripts()
