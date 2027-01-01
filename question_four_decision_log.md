# Question 4 Decision Log

## Data used

The analysis uses all 12 monthly files from the 2025 flight dataset. The study covers the full calendar year, from January to December 2025.

The selected variables are:

- `FlightDate`
- `OriginAirportID`
- `Origin`
- `Dest`
- `Distance`
- `Cancelled`
- `Diverted`
- `TaxiOut`

Each row represents a flight operation. Airports are identified using their airport ID and airport code.

## Route-mix categories

The same distance categories used in Question 1 were kept:

- Short: less than 500 miles.
- Medium: 500 to less than 1,250 miles.
- Long: 1,250 miles or more.

Monthly route-mix shares were calculated by dividing the number of flights in each category by the total number of flights with a valid distance in that month.

Flights with missing or invalid distance values cannot be assigned to a haul category and are not included in these shares.

## Monthly stability

To study changes throughout the year, flights were grouped by month and haul category. The percentage share of each category was calculated for every month.

Taxi-out times were also grouped by month. The median and 90th percentile were calculated to compare typical taxi-out times and the higher end of the distribution.

## Holiday and non-holiday comparison

The analysis uses the six holiday windows and weekday-matched control dates already selected in Question 2. This keeps the comparison consistent with the earlier analysis instead of comparing holidays with all other days.

For each airport and holiday window, we compared:

- The percentage-point change in short-, medium-, and long-haul shares.
- The change in median taxi-out time.
- The change in the 90th percentile of taxi-out time.

Airports were included in the route-mix comparison if they had at least 100 scheduled flights in both the holiday and matched non-holiday periods. For taxi-out comparisons, at least 100 usable taxi-out observations were required in each period.

## Taxi-out cleaning

Taxi-out values were converted to numeric values. An observation was considered usable when:

- The flight was not cancelled.
- The taxi-out value was finite.
- The taxi-out value was greater than zero.

Diverted flights were kept when they had a valid taxi-out value, following the approach used in Question 3.

Missing, zero, negative, and non-finite taxi-out values were not included in taxi-out calculations.

## Unusual airport-days

To identify unusual taxi-out days, flights were grouped by airport and date. The daily median and 90th percentile were calculated.

Only airport-days with at least 50 usable flights were included. A robust z-score was then calculated for each airport-day using that airport's median and median absolute deviation (MAD).

Airport-days with a robust z-score of 3.5 or higher were flagged as unusual. These observations were kept as possible outliers for investigation and were not automatically treated as errors or removed from the analysis.

## Outputs

The Question 4 tables were saved in:

`data/processed/question_four/`

The figures were saved in:

`figures/question_four/`

The outputs include monthly route-mix shares, monthly taxi-out statistics, airport holiday shifts, and unusual airport-day flags.

## Limitations

The results describe patterns and differences in the 2025 data. They do not prove that holidays caused changes in route mix or taxi-out times.

Differences between airports may also be related to their routes, airlines, flight volumes, and other operating conditions. The matched dates reduce weekday differences but cannot remove every possible difference between the periods.

Unusual airport-days should be investigated further before drawing conclusions about their causes.

## AI use

ChatGPT was used to assist with developing, reviewing, and explaining parts of the Question 4 analysis and its documentation. The code and outputs were run and checked in Google Colab.
