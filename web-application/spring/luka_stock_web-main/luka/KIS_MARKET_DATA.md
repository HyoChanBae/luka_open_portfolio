# Korea Investment & Securities Market Data

The web application uses the Korea Investment & Securities (KIS) Open API for current stock quotes, the USD/KRW conversion rate, and daily price history. The Java server handles authentication and market-data requests and returns quote data to the browser.

## Configuration

Keep `kis_devlp.yaml` outside the project. The default location is `~/KIS/config/kis_devlp.yaml`. To use a different directory, set `KIS_CONFIG_DIR` or pass `-Dkis.config.dir=...` to the JVM. The JVM property takes precedence over the environment variable.

Use the official configuration keys `my_app` and `my_sec` for market-data credentials and set `prod` to `https://openapi.koreainvestment.com:9443`. The integration uses read-only market-data endpoints. [KIS authentication example](https://github.com/koreainvestment/open-trading-api/blob/main/examples_llm/kis_auth.py)

The server can reuse valid tokens from `KISyyyyMMdd_prod` or the older `KISyyyyMMdd` files in the external configuration directory. It keeps newly issued tokens in memory and caches them under `target/kis-cache/` relative to the working directory. Keep that Git-ignored cache private because it contains access tokens.

KIS configuration is loaded on the first market-data request. Restart the server after rotating credentials so it reloads the configuration.

## How to Read the Data

| Data | Behavior |
| --- | --- |
| Supported markets | Korean KRX and US NASDAQ, NYSE, and AMEX. When a US symbol supplies an exchange, the lookup uses that exchange. Otherwise, the lookup tries the supported exchanges in sequence. |
| Current quote timestamp | `asOf` records when the server retrieved the quote. US quote timeliness depends on the market and the account's KIS data access. |
| USD/KRW | The rate comes from `t_rate` in the detailed overseas quote response. It is the rate KIS uses for KRW conversion in that response. |
| Daily candles | Dates follow the market's trading calendar. Historical bars use adjusted prices, and the current daily bar can change during the session. |
| History range | The one-year chart initially requests about 18 months of data to allow for chart padding. The five-year and all-history ranges request older pages. The time required and the oldest available date depend on KIS coverage. |
| Caching | Current quotes and exchange rates are cached for 60 seconds, and history is cached for 15 minutes. The shared client coordinates token issuance and request spacing. |
| Missing data | Invalid symbols, empty upstream responses, and upstream failures are surfaced as errors or empty data. |

## Verification

Use JDK 17 or later and Maven. From the `luka` directory, compile the tests and write the dependency classpath.

```sh
mvn test-compile dependency:build-classpath -Dmdep.outputFile=target/kis-classpath.txt
```

Run the Java `*Checks` classes directly. These checks have `main` methods. The following Windows PowerShell commands exercise authentication, quote handling, and history handling without live credentials.

```powershell
$kisCp = 'target/test-classes;target/classes;' + (Get-Content -Raw target/kis-classpath.txt).Trim()
java -cp $kisCp com.example.service.KisApiClientChecks
java -cp $kisCp com.example.service.StockCurrentPriceChecks
java -cp $kisCp com.example.service.StockPriceHistoryServiceChecks
```

The live checks require valid KIS configuration and network access. The first command verifies quotes and recent daily bars for Korean and US symbols, plus caching and KRW conversion. It writes market-data results to `target/kis-live-*.json`. The second verifies paging across the available history range.

```powershell
java -cp $kisCp com.example.service.KisLiveMarketDataChecks --live
java -cp $kisCp com.example.service.StockPriceHistoryServiceChecks --live-full
```

Run the JavaScript tests from the [web application directory](../README.md), which contains the `luka` subdirectory.

```sh
node --test luka/src/test/js/*.test.cjs
```

## Official KIS Examples

- [Domestic current quote](https://github.com/koreainvestment/open-trading-api/tree/main/examples_llm/domestic_stock/inquire_price)
- [Domestic historical prices](https://github.com/koreainvestment/open-trading-api/tree/main/examples_llm/domestic_stock/inquire_daily_itemchartprice)
- [Overseas quote details](https://github.com/koreainvestment/open-trading-api/tree/main/examples_llm/overseas_stock/price_detail)
- [Overseas daily price history](https://github.com/koreainvestment/open-trading-api/tree/main/examples_llm/overseas_stock/dailyprice)
