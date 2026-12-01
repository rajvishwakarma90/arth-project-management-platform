import { Link } from "react-router-dom";
import { EmptyState } from "../components/ui";

export default function NotFoundPage() {
  return (
    <EmptyState
      title="Page not found"
      text="The page you are looking for doesn't exist."
      action={<Link className="btn btn-primary" to="/">Go to dashboard</Link>}
    />
  );
}
