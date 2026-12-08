"use client";

import { Suspense, useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { ArchiveStateBanner } from "@/components/heritage/Primitives";

function RedirectInner() {
  const router = useRouter();
  const params = useSearchParams();
  useEffect(() => {
    const hasExhibition = params.get("exhibition");
    router.replace(hasExhibition ? "/exhibitions" : "/my-collections");
  }, [params, router]);

  return (
    <div className="mx-auto max-w-3xl p-8">
      <ArchiveStateBanner kind="loading" message="Redirecting to Curated Exhibitions / My Collections..." />
    </div>
  );
}

export default function LegacyCollectionsRedirect() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-3xl p-8"><ArchiveStateBanner kind="loading" message="Redirecting..." /></div>}>
      <RedirectInner />
    </Suspense>
  );
}
