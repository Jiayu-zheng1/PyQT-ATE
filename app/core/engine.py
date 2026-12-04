"""测试执行引擎：按 main.csv 顺序执行启用的测试项。"""

from datetime import datetime

from app.core.items import TEST_ITEMS
from app.core.result import StepResult, UnitResult


class TestEngine:
    def __init__(
        self,
        config,
        channel,
        ctx,
        stop_event,
        on_step_start=None,
        on_step_done=None,
        operator="",
    ):
        self.config = config
        self.channel = channel
        self.ctx = ctx
        self.stop_event = stop_event
        self.on_step_start = on_step_start
        self.on_step_done = on_step_done
        self.operator = operator

    def run(self) -> UnitResult:
        unit = UnitResult(
            sn=self.ctx.sn,
            station=self.channel.station,
            channel=self.channel.channel,
            fixture=self.channel.fixture,
            start_ts=datetime.now().isoformat(timespec="seconds"),
            operator=self.operator,
        )
        for spec in self.config.get_enabled_steps():
            if self.stop_event.is_set():
                break
            if self.on_step_start:
                self.on_step_start(spec)
            item_class = TEST_ITEMS.get(spec.item)
            if item_class is None:
                result = StepResult(
                    item=spec.item,
                    value=None,
                    raw="",
                    low="",
                    high="",
                    unit="",
                    verdict="FAIL",
                    elapsed_ms=0,
                    note="测试项未注册",
                )
            else:
                limit = self.config.limits.get(spec.item)
                if limit is None:
                    result = StepResult(
                        item=spec.item,
                        value=None,
                        raw="",
                        low="",
                        high="",
                        unit="",
                        verdict="FAIL",
                        elapsed_ms=0,
                        note="缺少限值",
                    )
                else:
                    result = item_class(spec, limit, self.ctx).run()
            unit.steps.append(result)
            if self.on_step_done:
                self.on_step_done(result)
            if not result.passed and self.config.stop_on_fail:
                break

        unit.end_ts = datetime.now().isoformat(timespec="seconds")
        unit.result = "PASS" if unit.steps and all(step.passed for step in unit.steps) else "FAIL"
        return unit
