"""
HealOS 2.0 - Sound Effects & Audio Visualizer Unit Tests
Verifies:
1. All 9 distinct futuristic system sound effects are implemented and mapped.
2. Real-time audio-reactive visualizer canvas and animation engine are implemented.
3. Master dynamics compressor, audio routing, and analyser integration.
4. Immediate mute controls, voice cancellation, and debouncing.
5. Strict non-interference: CPU scheduling, Deadlock Lab, System Overview, and APIs remain intact.
"""

import unittest
from dashboard.web_server import HTML_PAGE


class TestAudioAndVisualizer(unittest.TestCase):
    """Test suite verifying upgraded sound effects and audio-reactive visualizer in HealOS."""

    def test_audio_visualizer_dom_elements(self):
        """Verifies the audio visualizer container and canvas exist in the HTML header."""
        self.assertIn('id="audio-visualizer-container"', HTML_PAGE)
        self.assertIn('id="audio-visualizer-canvas"', HTML_PAGE)
        self.assertIn('id="btn-sound-toggle"', HTML_PAGE)

    def test_audio_pipeline_and_analyser_setup(self):
        """Verifies master gain, dynamics compressor, and analyser node routing."""
        self.assertIn("audioCtx.createDynamicsCompressor()", HTML_PAGE)
        self.assertIn("audioCtx.createAnalyser()", HTML_PAGE)
        self.assertIn("masterGain.connect(masterCompressor)", HTML_PAGE)
        self.assertIn("masterCompressor.connect(audioAnalyser)", HTML_PAGE)
        self.assertIn("audioAnalyser.connect(audioCtx.destination)", HTML_PAGE)

    def test_all_nine_required_sound_effects_implemented(self):
        """Verifies that all 9 required distinct sound synthesis functions are implemented."""
        required_functions = [
            ("Process/resource request", "sndResourceRequest"),
            ("Resource acquired", "sndResourceAcquired"),
            ("Process blocked", "sndProcessBlocked"),
            ("Deadlock detected", "sndDeadlockDetected"),
            ("Recovery started", "sndRecoveryStarted"),
            ("Recovery successful", "sndRecoverySuccessful"),
            ("Process resumed", "sndProcessResumed"),
            ("Simulation completed", "sndSimulationCompleted"),
            ("Application crash", "sndApplicationCrash"),
        ]
        for name, func_name in required_functions:
            self.assertIn(f"function {func_name}()", HTML_PAGE, f"Missing sound synthesis function for {name}: {func_name}")

    def test_sound_dispatcher_event_mappings(self):
        """Verifies that playSound(event) dispatches all required events to the upgraded sound voices."""
        required_event_cues = [
            # 1. Process or resource request
            "RES_REQUEST",
            # 2. Resource acquired
            "RES_ACQUIRE",
            # 3. Process blocked / preempted
            "PROC_BLOCKED",
            "PROC_PREEMPT",
            # 4. Deadlock detected
            "DEADLOCK_ALERT",
            "DEADLOCK_CYCLE",
            # 5. Recovery started
            "RECOVERY_START",
            # 6. Recovery successful
            "RECOVERY_PASS",
            "DEADLOCK_RESOLVED",
            # 7. Process resumed / unblocked
            "PROC_UNBLOCK",
            "PROC_START",
            # 8. Simulation completed
            "ALL_COMPLETE",
            "PROC_COMPLETE",
            # 9. Application crash
            "CRASH_WARN",
        ]
        for cue in required_event_cues:
            self.assertIn(f"'{cue}'", HTML_PAGE, f"Missing event cue mapping in playSound: {cue}")

    def test_immediate_mute_controls_and_debouncing(self):
        """Verifies that toggleSound and stopAllSoundsImmediate immediately silence master gain and stop voices."""
        self.assertIn("function stopAllSoundsImmediate()", HTML_PAGE)
        self.assertIn("function toggleSound()", HTML_PAGE)
        self.assertIn("masterGain.gain.setValueAtTime(0.0", HTML_PAGE)
        self.assertIn("scheduledAudioTimers.forEach", HTML_PAGE)
        self.assertIn("lastSoundTimestamp", HTML_PAGE)  # Debounce tracking

    def test_real_time_reactive_visualizer_engine(self):
        """Verifies frequency analysis, bar smoothing, peak hold, and idle states."""
        self.assertIn("function renderAudioVisualizer()", HTML_PAGE)
        self.assertIn("requestAnimationFrame(renderAudioVisualizer)", HTML_PAGE)
        self.assertIn("audioAnalyser.getByteFrequencyData", HTML_PAGE)
        self.assertIn("visBarHeights", HTML_PAGE)
        self.assertIn("visPeakHeights", HTML_PAGE)
        self.assertIn("visPeakDecay", HTML_PAGE)

    def test_core_os_tabs_and_unrelated_functionality_preserved(self):
        """Strict non-interference test: confirms core OS features, tabs, and controls remain intact."""
        self.assertIn('id="tab-overview"', HTML_PAGE)
        self.assertIn('id="tab-process-lab"', HTML_PAGE)
        self.assertIn('id="tab-deadlock"', HTML_PAGE)
        self.assertIn('function switchMainTab', HTML_PAGE)
        self.assertIn('function renderOverview', HTML_PAGE)
        self.assertIn('function renderScheduler', HTML_PAGE)
        self.assertIn('function renderDeadlock', HTML_PAGE)


if __name__ == "__main__":
    unittest.main()
