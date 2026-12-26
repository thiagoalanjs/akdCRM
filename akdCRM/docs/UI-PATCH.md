# Interface correction: pipeline and GTK contrast

This update replaces presentation and test files only. It does not replace the database, data directories, compiler, worker source, or executable.

- Explicit light GTK theme and readable pop-up menu, selected row and dialog title colors.
- Select an open opportunity to enable its actions; the next stage is named on the button.
- Lead → Qualified → Proposal → Won; Mark lost can close any open opportunity.
- Won/Lost are final states. Confirmation is required for both closing actions.
- Clear visible success/error banner; selected record retained after refresh when it remains visible.
- Complete is enabled only for an open activity.
- Currency values in the table use Brazilian display formatting.

Verification: 18/18 worker integration checks passed, including closed-stage rejection and forecast. Five headless presentation regression groups passed (CSS parse, action states, advance dispatch, loss confirmation, BRL format). These are not GUI clicks: the test environment has no functional graphical display. Verify actual menus and interactions on Ubuntu.

Apply the archive in the existing akdCRM directory. Do not rerun demo.sh to resume an old demo database: demo.sh generates a new isolated database every time. Use the database path printed by the original demo command:
```sh
AKDCRM_DEMO=1 AKDCRM_DB="/path/to/your/data/demo.XXXXXX/crm.sqlite" ./run.sh
```
For the regular database, use ./run.sh.
