# Production gates still outstanding

1. Verify BNB Aave market addresses through the live PoolAddressesProvider.
2. Implement RPC reads for reserve configuration, decimals, oracle prices and user positions.
3. Build complete candidate discovery with historical backfill and chain-reorg handling.
4. Fetch executable PancakeSwap quotes for exact routes and amounts; include fees, impact, slippage and MEV.
5. Simulate the exact liquidation/swap/flash-loan repayment transaction on a BNB fork.
6. Add monitoring, retries, nonce management, circuit breakers, allowlists, capital caps and emergency pause.
7. Obtain independent smart-contract and operational security review.
8. Only then consider a separately gated signer/executor. Never place seed phrases in the application.

This release intentionally contains no live transaction execution.
