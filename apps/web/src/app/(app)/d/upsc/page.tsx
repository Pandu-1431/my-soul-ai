import { redirect } from "next/navigation";

/** "Open workspace" for UPSC goes to the main UPSC page. */
export default function UpscWorkspace() {
  redirect("/upsc");
}
