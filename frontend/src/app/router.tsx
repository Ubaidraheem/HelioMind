import { Link, Route, Routes } from 'react-router-dom';
import { Card } from '../design/primitives/Card';
import { EmptyState } from '../design/primitives/EmptyState';
import { WorkspacePage } from '../features/workspace/WorkspacePage';
import { DesignPage } from '../features/design/DesignPage';
import { AssumptionsPage } from '../features/assumptions/AssumptionsPage';
import { workspaceScreens } from './navigation';
import { AppShell } from './AppShell';
import { SetupWizard } from '../features/wizard/SetupWizard';
import { TariffWeatherPage, ZonesPage } from '../features/wizard/ConfigurationPages';

function MissingPage() {
  return (
    <>
      <h1 tabIndex={-1}>Page not found</h1>
      <Card>
        <EmptyState
          title="Let’s find your way back."
          description="This address does not belong to your workspace."
          action={
            <Link className="button button-primary" to="/">
              Return to Command Center
            </Link>
          }
        />
      </Card>
    </>
  );
}
export function AppRoutes() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        {workspaceScreens.map((screen) => (
          <Route
            key={screen.path}
            path={screen.path}
            element={
              screen.path === '/setup' ? (
                <SetupWizard />
              ) : screen.path === '/zones' ? (
                <ZonesPage />
              ) : screen.path === '/tariff-weather' ? (
                <TariffWeatherPage />
              ) : (
                <WorkspacePage screen={screen} />
              )
            }
          />
        ))}
        <Route path="/design" element={<DesignPage />} />
        <Route path="/assumptions" element={<AssumptionsPage />} />
        <Route path="*" element={<MissingPage />} />
      </Route>
    </Routes>
  );
}
