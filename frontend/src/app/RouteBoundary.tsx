import { Component, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../design/primitives/Button';
import { Card } from '../design/primitives/Card';

export class RouteBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <Card className="analysis-card" role="alert">
        <h1 tabIndex={-1}>This view could not load</h1>
        <p>Your saved scenarios and browser draft remain available.</p>
        <div className="analysis-toolbar">
          <Button
            onClick={() => {
              this.setState({ failed: false });
            }}
          >
            Retry view
          </Button>
          <Link className="button button-secondary" to="/setup">
            Open Setup
          </Link>
        </div>
      </Card>
    );
  }
}
