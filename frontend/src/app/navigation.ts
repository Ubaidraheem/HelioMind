import {
  Activity,
  BatteryCharging,
  ChartNoAxesCombined,
  ClipboardList,
  LayoutDashboard,
  ListChecks,
  Settings2,
  SlidersHorizontal,
  Sun,
  type LucideIcon,
} from 'lucide-react';

export interface WorkspaceScreen {
  path: string;
  label: string;
  shortLabel: string;
  group: string;
  icon: LucideIcon;
  description: string;
  emptyTitle: string;
}
export const workspaceScreens: readonly WorkspaceScreen[] = [
  {
    path: '/',
    label: 'Command Center',
    shortLabel: 'Overview',
    group: 'Workspace',
    icon: LayoutDashboard,
    description: 'A clearer view of solar, storage and comfort.',
    emptyTitle: 'Make room for a smarter energy day.',
  },
  {
    path: '/timeline',
    label: 'Timeline Explorer',
    shortLabel: 'Timeline',
    group: 'Workspace',
    icon: Activity,
    description: 'Every interval. Every flow. Every decision, explained.',
    emptyTitle: 'Your day, one decision at a time.',
  },
  {
    path: '/setup',
    label: 'Welcome and Setup Wizard',
    shortLabel: 'Setup wizard',
    group: 'Configure',
    icon: ListChecks,
    description: 'Give your energy plan a place to start.',
    emptyTitle: 'A plan shaped around your space.',
  },
  {
    path: '/zones',
    label: 'Zones and Appliances',
    shortLabel: 'Zones & appliances',
    group: 'Configure',
    icon: Settings2,
    description: 'The rooms and everyday loads that make your site unique.',
    emptyTitle: 'Every room has a role.',
  },
  {
    path: '/tariff-weather',
    label: 'Tariff and Weather',
    shortLabel: 'Tariff & weather',
    group: 'Configure',
    icon: Sun,
    description: 'Bring changing prices and changing skies into focus.',
    emptyTitle: 'See the conditions behind the plan.',
  },
  {
    path: '/what-if',
    label: 'What-If Lab',
    shortLabel: 'What-If Lab',
    group: 'Explore',
    icon: SlidersHorizontal,
    description: 'Explore the choices that could change your energy day.',
    emptyTitle: 'A little curiosity. A clearer choice.',
  },
  {
    path: '/resilience',
    label: 'Resilience Simulator',
    shortLabel: 'Resilience',
    group: 'Explore',
    icon: BatteryCharging,
    description: 'Understand what matters when the grid goes quiet.',
    emptyTitle: 'Keep the essentials in view.',
  },
  {
    path: '/advisor',
    label: 'Investment Advisor',
    shortLabel: 'Investment advisor',
    group: 'Explore',
    icon: ChartNoAxesCombined,
    description: 'Look at future energy investments with more context.',
    emptyTitle: 'Build a clearer case for what comes next.',
  },
  {
    path: '/reports',
    label: 'Reports and Scenarios',
    shortLabel: 'Reports & scenarios',
    group: 'Library',
    icon: ClipboardList,
    description: 'A home for the plans and comparisons you want to keep.',
    emptyTitle: 'Good decisions deserve a record.',
  },
];
