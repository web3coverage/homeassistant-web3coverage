# web3coverage crypto for Home Assistant

Crypto prices and market stats from [web3coverage.com](https://web3coverage.com/?utm_source=homeassistant&utm_medium=addon) as Home Assistant sensors.

## Sensors

- One price sensor per coin in USD. Attributes: `change_24h`, `coin_name`, `market_cap_usd` and `url`.
- Fear and Greed index.
- Total market cap in USD.
- BTC dominance in percent.

Data refreshes every 5 minutes. Coins from the top 100 by market cap are covered. A coin that leaves the top 100 becomes unavailable.

Requires Home Assistant 2024.12 or newer.

## Install

1. In HACS, add this repository as a custom repository of type Integration.
2. Install **web3coverage crypto** and restart Home Assistant.
3. Go to Settings, Devices and services, Add integration, and pick **web3coverage crypto**.
4. Enter the symbols to track. The default is `BTC,ETH,SOL`. You can change them later in the integration options.

To install by hand, copy `custom_components/web3coverage` into your `config/custom_components` folder.

## Data and privacy

The data is read-only and comes from the public web3coverage endpoint `https://web3coverage.com/mcp`. No API key or account is needed. The integration collects nothing. Links to the site carry utm tags only. Privacy policy: https://web3coverage.com/en/privacy.

## Contact

help@web3coverage.com.
