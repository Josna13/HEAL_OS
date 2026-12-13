"""
Unit and Integration Tests for HealOS CPU Scheduling Algorithm Comparison Feature.
Verifies:
1. Identical process inputs across FCFS, Preemptive SJF (SRTF), Round Robin, and Non-Preemptive Priority.
2. Exact preemption behavior in SJF (SRTF) and Round Robin, and strict non-preemption in Priority & FCFS.
3. CPU idle period handling and consistent tie-breaking (arrival_time, then pid).
4. Mathematical consistency of CT, TAT (= CT - AT), WT (= TAT - BT), RT (= First Start - AT) against Gantt charts.
5. Automatic winner identification across criteria (lowest WT, TAT, RT, and balanced/selected overall).
6. Web dashboard HTML elements and HTTP /api/action ('compare_all_algorithms') + /api/status integration.
7. Preservation of existing single-algorithm scheduling behavior (including non-preemptive run_sjf).
"""

import json
import time
import urllib.error
import urllib.request
import pytest

from dashboard.cpu_scheduler import CPUScheduler, ScheduledProcess
from dashboard.web_server import HTML_PAGE, WebDashboardServer


def _assert_gantt_matches_metrics(algo_result: dict) -> None:
    """Cross-checks every process metric directly against the generated Gantt chart blocks."""
    gantt = algo_result["gantt"]
    procs = algo_result["processes"]
    assert len(gantt) > 0

    # Gantt must be contiguous from 0 to total_duration
    assert gantt[0]["start"] == 0
    for idx in range(1, len(gantt)):
        assert gantt[idx]["start"] == gantt[idx - 1]["end"], f"Gap or overlap in Gantt at block {idx}"
    assert gantt[-1]["end"] == algo_result["total_duration"]

    for p in procs:
        lbl = p["label"]
        p_blocks = [b for b in gantt if b["label"] == lbl]
        assert len(p_blocks) >= 1, f"Process {lbl} never ran in Gantt"
        total_exec = sum(b["duration"] for b in p_blocks)
        first_start = p_blocks[0]["start"]
        completion = p_blocks[-1]["end"]

        assert total_exec == p["burst_time"], f"{lbl}: Gantt burst sum {total_exec} != {p['burst_time']}"
        assert p["first_start_time"] == first_start
        assert p["completion_time"] == completion
        assert p["turnaround_time"] == completion - p["arrival_time"]
        assert p["waiting_time"] == p["turnaround_time"] - p["burst_time"]
        assert p["response_time"] == first_start - p["arrival_time"]
        assert p["waiting_time"] >= 0
        assert p["response_time"] >= 0


class TestPreemptiveSJFAndComparison:
    """Validates Preemptive SJF, Non-Preemptive Priority, RR, FCFS, and full comparison logic."""

    def test_preemptive_sjf_exact_trace(self):
        """
        Inputs: P1(AT=0,BT=7), P2(AT=2,BT=4), P3(AT=4,BT=1), P4(AT=5,BT=4)
        Expected Gantt: [P1 0..2][P2 2..4][P3 4..5][P2 5..7][P4 7..11][P1 11..16]
        """
        procs = CPUScheduler.get_default_processes()
        res = CPUScheduler.run_sjf_preemptive(procs)
        blocks = [(b.label, b.start, b.end) for b in res.gantt_chart]
        assert blocks == [
            ("P1", 0, 2),
            ("P2", 2, 4),
            ("P3", 4, 5),
            ("P2", 5, 7),
            ("P4", 7, 11),
            ("P1", 11, 16),
        ]
        pmap = {p.label: p for p in res.processes}
        assert pmap["P1"].completion_time == 16 and pmap["P1"].waiting_time == 9 and pmap["P1"].response_time == 0
        assert pmap["P2"].completion_time == 7 and pmap["P2"].waiting_time == 1 and pmap["P2"].response_time == 0
        assert pmap["P3"].completion_time == 5 and pmap["P3"].waiting_time == 0 and pmap["P3"].response_time == 0
        assert pmap["P4"].completion_time == 11 and pmap["P4"].waiting_time == 2 and pmap["P4"].response_time == 2
        assert round(res.avg_waiting_time, 2) == 3.0
        assert round(res.avg_turnaround_time, 2) == 7.0
        assert round(res.avg_response_time, 2) == 0.5
        assert round(res.avg_completion_time, 2) == 9.75

    def test_cpu_idle_gaps_handled_across_all_algorithms(self):
        """Verifies all four algorithms accurately insert IDLE blocks and compute CT/TAT/WT/RT."""
        procs = [
            ScheduledProcess(pid=1, label="P1", arrival_time=2, burst_time=3, priority=2),
            ScheduledProcess(pid=2, label="P2", arrival_time=8, burst_time=2, priority=1),
        ]
        comp = CPUScheduler.compare_algorithms_detailed(procs, quantum=2)
        for algo in comp["algorithms"]:
            _assert_gantt_matches_metrics(algo)
            idle_blocks = [b for b in algo["gantt"] if b["label"] == "IDLE"]
            assert idle_blocks == [
                {"label": "IDLE", "start": 0, "end": 2, "duration": 2},
                {"label": "IDLE", "start": 5, "end": 8, "duration": 3},
            ]
            assert algo["avg_waiting_time"] == 0.0
            assert algo["avg_response_time"] == 0.0

    def test_priority_remains_non_preemptive_while_sjf_preempts(self):
        """
        At t=0 P1(AT=0,BT=6,Prio=3) starts.
        At t=1 P2(AT=1,BT=2,Prio=1) arrives.
        - Preemptive SJF MUST preempt P1 at t=1 (rem 5 > 2).
        - Non-Preemptive Priority MUST let P1 finish 0..6 despite P2 having higher priority 1.
        """
        procs = [
            ScheduledProcess(pid=1, label="P1", arrival_time=0, burst_time=6, priority=3),
            ScheduledProcess(pid=2, label="P2", arrival_time=1, burst_time=2, priority=1),
        ]
        comp = CPUScheduler.compare_algorithms_detailed(procs, quantum=2)

        sjf = comp["by_key"]["SJF"]
        assert [(b["label"], b["start"], b["end"]) for b in sjf["gantt"]] == [
            ("P1", 0, 1),
            ("P2", 1, 3),
            ("P1", 3, 8),
        ]

        prio = comp["by_key"]["PRIORITY"]
        assert [(b["label"], b["start"], b["end"]) for b in prio["gantt"]] == [
            ("P1", 0, 6),
            ("P2", 6, 8),
        ]

        for algo in comp["algorithms"]:
            _assert_gantt_matches_metrics(algo)

    def test_consistent_tie_breaking_no_spurious_sjf_preemption(self):
        """When newly arriving job has equal remaining time to running job, running job keeps CPU."""
        procs = [
            ScheduledProcess(pid=1, label="P1", arrival_time=0, burst_time=4, priority=1),
            ScheduledProcess(pid=2, label="P2", arrival_time=2, burst_time=2, priority=1),
        ]
        # At t=2, P1 has remaining=2 and P2 arrives with burst=2 -> equal, P1 arrived earlier so no preemption
        res = CPUScheduler.run_sjf_preemptive(procs)
        assert [(b.label, b.start, b.end) for b in res.gantt_chart] == [
            ("P1", 0, 4),
            ("P2", 4, 6),
        ]
        assert res.context_switches == 1

    def test_compare_algorithms_different_winners_per_metric(self):
        """
        Verifies different criteria select appropriate winners rather than hardcoding one universally best algorithm.
        Workload where SJF minimizes WT/TAT while RR minimizes RT for a later interactive job.
        """
        procs = [
            ScheduledProcess(pid=1, label="P1", arrival_time=0, burst_time=10, priority=2),
            ScheduledProcess(pid=2, label="P2", arrival_time=1, burst_time=5, priority=3),
            ScheduledProcess(pid=3, label="P3", arrival_time=2, burst_time=4, priority=1),
        ]
        comp_wt = CPUScheduler.compare_algorithms_detailed(procs, quantum=2, criterion="waiting_time")
        comp_rt = CPUScheduler.compare_algorithms_detailed(procs, quantum=2, criterion="response_time")

        for algo in comp_wt["algorithms"]:
            _assert_gantt_matches_metrics(algo)

        # SJF minimizes WT & TAT; RR minimizes RT here
        assert "SJF" in comp_wt["winners"]["lowest_wt"]["keys"]
        assert "RR" in comp_rt["winners"]["lowest_rt"]["keys"]
        assert comp_wt["winners"]["overall"]["keys"] != comp_rt["winners"]["overall"]["keys"]
        assert "not declare" not in comp_wt["explanation"].lower()
        assert "universally" in comp_wt["explanation"].lower()

    def test_existing_non_preemptive_run_sjf_preserved(self):
        """Strict non-interference: existing single-algo CPUScheduler.run_sjf remains non-preemptive."""
        procs = CPUScheduler.get_default_processes()
        np_sjf = CPUScheduler.run_sjf(procs)
        assert [(b.label, b.start, b.end) for b in np_sjf.gantt_chart] == [
            ("P1", 0, 7),
            ("P3", 7, 8),
            ("P2", 8, 12),
            ("P4", 12, 16),
        ]


class TestComparisonWebUIAndAPI:
    """Validates Web UI HTML presence and /api/action & /api/status comparison endpoints."""

    def test_html_contains_comparison_ui_elements(self):
        assert 'id="btn-compare-all"' in HTML_PAGE
        assert "Compare All Algorithms" in HTML_PAGE
        assert 'id="sch-comparison-panel"' in HTML_PAGE
        assert 'id="cmp-summary-table"' in HTML_PAGE
        assert 'id="cmp-individual-grid"' in HTML_PAGE
        assert 'id="cmp-criterion-select"' in HTML_PAGE
        assert 'id="cmp-quantum-input"' in HTML_PAGE
        assert "function runAlgorithmComparison()" in HTML_PAGE
        assert "function renderAlgorithmComparison(" in HTML_PAGE

    def test_web_api_compare_all_algorithms_endpoint(self):
        server = WebDashboardServer(port=8897)
        server.start()
        time.sleep(0.4)
        try:
            payload = {
                "action": "compare_all_algorithms",
                "quantum": 3,
                "criterion": "turnaround_time",
                "processes": [
                    {"pid": 1, "label": "J1", "arrival_time": 0, "burst_time": 8, "priority": 3},
                    {"pid": 2, "label": "J2", "arrival_time": 1, "burst_time": 3, "priority": 1},
                    {"pid": 3, "label": "J3", "arrival_time": 2, "burst_time": 2, "priority": 2},
                ],
            }
            req = urllib.request.Request(
                "http://127.0.0.1:8897/api/action",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                body = json.loads(resp.read().decode("utf-8"))

            assert body["status"] == "ok"
            cmp = body["comparison"]
            assert cmp["quantum"] == 3
            assert cmp["criterion"] == "turnaround_time"
            assert [a["key"] for a in cmp["algorithms"]] == ["FCFS", "SJF", "RR", "PRIORITY"]
            for a in cmp["algorithms"]:
                _assert_gantt_matches_metrics(a)

            # Verify /api/status includes scheduler_comparison_detailed synced to same data
            with urllib.request.urlopen("http://127.0.0.1:8897/api/status", timeout=5) as resp:
                status_body = json.loads(resp.read().decode("utf-8"))
            assert "scheduler_comparison_detailed" in status_body
            assert status_body["scheduler_comparison_detailed"]["quantum"] == 3

            # Verify validation rejects invalid burst time <= 0
            bad_req = urllib.request.Request(
                "http://127.0.0.1:8897/api/action",
                data=json.dumps({
                    "action": "compare_all_algorithms",
                    "processes": [{"label": "Bad", "arrival_time": 0, "burst_time": 0, "priority": 1}],
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with pytest.raises(urllib.error.HTTPError) as exc_info:
                urllib.request.urlopen(bad_req, timeout=5)
            assert exc_info.value.code == 400
        finally:
            server.stop()
