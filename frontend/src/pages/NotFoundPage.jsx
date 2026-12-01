import { Link } from "react-router-dom";
import Icon from "../components/Icon";
import { EmptyState } from "../components/ui";

export default function NotFoundPage() {
  return (
    <div className="card">
      <EmptyState
        icon="alert"
        title="Page not found"
        text="The page you are looking for doesn't exist or was moved."
        action={
          <Link className="btn btn-primary" to="/">
            <Icon name="dashboard" /> Go to dashboard
          </Link>
        }
      />
    </div>
  );
}
