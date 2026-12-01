import * as React from "react";
import { Badge } from "@/components/ui/badge";
import { ResourcePage, type ResourceConfig } from "@/features/resource/ResourcePage";
import { P } from "@/lib/permissions";
import { formatDate } from "@/lib/utils";

const strong = (v: React.ReactNode) => <span className="font-medium">{v}</span>;
const dash = (v: unknown) => (v === null || v === undefined || v === "" ? <span className="text-muted-foreground">—</span> : (v as React.ReactNode));

const categoryFields: ResourceConfig["fields"] = [
  {
    name: "code",
    label: "Category code",
    required: true,
    createOnly: true,
    maxLength: 32,
    placeholder: "e.g. CS",
    hint: "Short unique category identifier. Uppercase, e.g. CS, ENG, MATH. Cannot be changed later.",
  },
  {
    name: "name",
    label: "Name",
    required: true,
    maxLength: 120,
    placeholder: "e.g. Computer Science",
  },
  {
    name: "parentId",
    label: "Parent category (optional)",
    type: "select",
    optionsFrom: {
      endpoint: "/course-categories",
      label: (r) => `${r.name} (${r.code})`,
    },
    hint: "Leave empty for a top-level category.",
  },
  {
    name: "description",
    label: "Description",
    type: "textarea",
    maxLength: 500,
    placeholder: "Brief overview of topics covered in this category...",
  },
];

export function CategoriesPage() {
  const config: ResourceConfig = {
    title: "Course Categories",
    singular: "category",
    endpoint: "/course-categories",
    readPermission: P.COURSE_VIEW,
    managePermission: P.COURSE_CATEGORY_MANAGE,
    defaultSort: "name",
    statusActions: false,
    deletable: true,
    historyEntity: "course_category",
    breadcrumbSection: "Courses",
    description: "Organize courses into hierarchical subjects, disciplines, and study tracks.",
    emptyTitle: "No course categories created yet",
    emptyDescription: "Create the first category to start organizing course curricula across the institution.",
    columns: [
      {
        id: "name",
        header: "Category",
        sortKey: "name",
        cell: (r) => strong(r.name),
      },
      {
        id: "code",
        header: "Code",
        sortKey: "code",
        cell: (r) => <Badge variant="outline">{r.code}</Badge>,
      },
      {
        id: "parent",
        header: "Parent Category",
        cell: (r) => dash(r.parentName),
      },
      {
        id: "courses",
        header: "Courses",
        cell: (r) => (
          <span className="text-sm font-medium">
            {r.courseCount ?? 0}
          </span>
        ),
      },
      {
        id: "updated",
        header: "Updated",
        sortKey: "updatedAt",
        cell: (r) => formatDate(r.updatedAt),
      },
    ],
    fields: categoryFields,
  };

  return <ResourcePage config={config} />;
}
