/*
 * "Activity" page: everything that happened in my projects, newest first.
 * Also shows entries of projects that were deleted, or that I was removed
 * from (only what happened while I was a member).
 */
import { activityApi } from "../api/endpoints";
import ActivityFeed from "../components/ActivityFeed";

export default function ActivityPage() {
  return (
    <>
      <div className="page-header">
        <div>
          <h1>Activity</h1>
          <p className="muted">What happened in your projects: new tasks, assignments, status changes, members and deletions.</p>
        </div>
      </div>
      <div className="card">
        <ActivityFeed
          fetchPage={activityApi.listMine}
          showProject
          emptyText="When you or your teammates create projects or tasks, it will show up here."
        />
      </div>
    </>
  );
}
