"""月度调仓编排逻辑。参见 docs/OPERATIONS.md 第 3 步。

本模块将各功能模块串联起来，但**没有**接入真实的数据/券商接口——
在投入真实资金前，请为 `StockDataSource`（universe.py）和
`FundamentalsDataSource`（factors.py）接入真实实现。
在此之前，它只是一个可用于模拟数据/回测数据的模板。
"""

import sys

from config import DEFAULT_CONFIG
from factors import rank_candidates, score_universe
from portfolio import target_position_weights
from universe import build_universe


def run_monthly_rebalance(data_source, fundamentals_source, config=DEFAULT_CONFIG):
    """执行 docs/OPERATIONS.md 第 3 步中只读的规划部分
    （第 1-5 步：刷新股票池 -> 打分 -> 排序 -> 目标权重）。
    下单执行（第 6 步）刻意留给具体券商的集成实现，
    因为下单是不可逆操作，在没有明确、经过审核的真实账户连接前，
    绝不能无人值守地运行。
    """
    universe = build_universe(data_source, config.universe)
    if not universe:
        raise RuntimeError("筛选后股票池为空 —— 请检查数据源/筛选条件")

    scores = score_universe(universe, fundamentals_source, config.factor_weights)
    candidates = rank_candidates(scores, top_n=config.portfolio.max_positions)
    weights = target_position_weights(candidates, config.portfolio)

    return {
        "universe_size": len(universe),
        "candidates": candidates,
        "target_weights": weights,
    }


if __name__ == "__main__":
    print(
        "尚未接入真实数据源。请针对你的行情数据供应商实现 StockDataSource "
        "（src/universe.py）和 FundamentalsDataSource（src/factors.py），"
        "然后用这些实现调用 run_monthly_rebalance()。"
        "投入真实资金前，请先完成 docs/OPERATIONS.md 第 0 步要求的"
        "回测/模拟交易验证。",
        file=sys.stderr,
    )
    sys.exit(1)
