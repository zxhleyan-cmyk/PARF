# Generate a class-call strategy from empty memory and check the recorded target.
from para.proof_strategy_agent import AgentMemory, ProofStrategyAgent

agent = ProofStrategyAgent(AgentMemory())
strategy, trace = agent.plan("canCallClass", memory_enabled=False)
assert strategy.target == "canCallClass"
assert trace.target == "canCallClass"
print("OK proof_strategy_agent", strategy.strategy_id)
