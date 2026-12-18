import { Link, Route, Routes } from 'react-router-dom';
import { lazy, Suspense } from 'react';
import { AnalysisProvider } from '../features/analysis/AnalysisProvider';
import CommandCenter from '../features/analysis/CommandCenter';
import { Skeleton } from '../design/primitives/Skeleton';
import { Card } from '../design/primitives/Card';
import { EmptyState } from '../design/primitives/EmptyState';
import { WorkspacePage } from '../features/workspace/WorkspacePage';
import { DesignPage } from '../features/design/DesignPage';
import { AssumptionsPage } from '../features/assumptions/AssumptionsPage';
import { workspaceScreens } from './navigation';
import { AppShell } from './AppShell';
import { SetupWizard } from '../features/wizard/SetupWizard';
import { TariffWeatherPage, ZonesPage } from '../features/wizard/ConfigurationPages';

const TimelineExplorer = lazy(() => import('../features/analysis/TimelineExplorer'));
const WhatIf = lazy(() =>
  import('../features/explore/WhatIf').then((module) => ({ default: module.WhatIf })),
);
const Resilience = lazy(() =>
  import('../features/explore/Resilience').then((module) => ({ default: module.Resilience })),
);
const Advisor = lazy(() =>
  import('../features/explore/Advisor').then((module) => ({ default: module.Advisor })),
);

const Reports = lazy(() => import('../features/reports/Reports'));

const explorerRoutes = new Map([
  ['/reports', Reports],
  ['/what-if', WhatIf],
  ['/resilience', Resilience],
  ['/advisor', Advisor],
]);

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
    <AnalysisProvider>
      <Routes>
        <Route element={<AppShell />}>
          {workspaceScreens.map((screen) => {
            const Explorer = explorerRoutes.get(screen.path);
            return (
              <Route
                key={screen.path}
                path={screen.path}
                element={
                  Explorer ? (
                    <Suspense
                      fallback={
                        <div>
                          <h1 tabIndex={-1}>{screen.label}</h1>
                          <Skeleton />
                        </div>
                      }
                    >
                      <Explorer />
                    </Suspense>
                  ) : screen.path === '/' ? (
                    <CommandCenter />
                  ) : screen.path === '/timeline' ? (
                    <Suspense
                      fallback={
                        <div>
                          <h1 tabIndex={-1}>Timeline Explorer</h1>
                          <Skeleton label="Loading timeline charts" />
                        </div>
                      }
                    >
                      <TimelineExplorer />
                    </Suspense>
                  ) : screen.path === '/setup' ? (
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
            );
          })}
          <Route path="/design" element={<DesignPage />} />
          <Route path="/assumptions" element={<AssumptionsPage />} />
          <Route path="*" element={<MissingPage />} />
        </Route>
      </Routes>
    </AnalysisProvider>
  );
}
