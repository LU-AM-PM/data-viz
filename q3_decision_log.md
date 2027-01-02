# Q3 Decision Log
During the selected 2025 holiday periods, how does gate-to-takeoff time vary between airports where short-, medium-, or long-haul flights make up the largest share of scheduled departures?

## Decisions

| Decision | What I did and why |
| --- | --- |
| **Measure gate-to-takeoff time** | I used `TaxiOut`, which measures the time in minutes from when a flight leaves the gate to when it takes off. |
| **Use the six holiday windows from Q2** | I used the same six holiday windows and eligible departure airports as Q2 so the taxi-out analysis would be based on the same airport profiles. |
| **Group airports by flight distance for each holiday** | I assigned each airport to the distance category with the largest share of its scheduled departures during that holiday. That share could be below 50%, and an airport could change groups between holidays. I excluded cases where two or more categories tied for the largest share. |
| **Include all usable departures from each airport** | I used every departure with a usable taxi-out time at each eligible airport, regardless of the individual flight’s distance. This let me compare taxi-out times based on each airport’s overall mix of flights. |
| **Filter and audit taxi-out records** | I included non-cancelled flights with positive, finite taxi-out times. I kept diverted flights with valid values because their taxi-out time was measured at the departure airport. I counted missing and invalid values by cancellation and diversion status to document the exclusions. |
| **Review unusually long taxi-out times** | I reviewed the ten longest usable taxi-out times alongside their departure airport, destination, and airline. I kept positive, finite values so unusually long waits stayed visible in the analysis. |
| **Compare the full distribution, median, and 90th percentile** | I used one cumulative distribution chart per holiday to show the percentage of flights that took off within a given time. The median shows the midpoint, and the 90th percentile (P90) shows the time within which about 90% of flights took off. I also reported the number of flights and airports in each group. |
| **Check whether busier airports influenced the comparison** | The main analysis gave each flight equal weight, so airports with more flights contributed more. As a check, I calculated the median and P90 separately for each airport with at least 50 usable flights in that holiday. I then took the median of the airport medians and the median of the airport P90s within each distance group, giving each included airport equal weight. |

## Limitations

The comparison describes how taxi-out times varied across airport groups. Airport size, geography, weather, and traffic may also contribute to those differences.
