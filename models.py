from __future__ import annotations

from pydantic import BaseModel, Field


class PersonalInfo(BaseModel):
    full_name: str = Field(default="", description="Full name of the staff/consultant")
    date_of_birth: str = Field(default="", description="Date of birth (DD/MM/YYYY or as found)")
    nationality: str = Field(default="", description="Nationality")
    email: str = Field(default="", description="Email address")
    phone: str = Field(default="", description="Phone number")
    address: str = Field(default="", description="Mailing or residential address")


class Education(BaseModel):
    institution: str = Field(default="", description="School, college, or university attended")
    degree: str = Field(default="", description="Degree, certificate, or specialization obtained")
    date_obtained: str = Field(default="", description="Year or date the degree was obtained")


class LanguageProficiency(BaseModel):
    language: str = Field(default="", description="Language name")
    speaking: str = Field(default="", description="Proficiency in speaking: Good, Fair, or Poor")
    reading: str = Field(default="", description="Proficiency in reading: Good, Fair, or Poor")
    writing: str = Field(default="", description="Proficiency in writing: Good, Fair, or Poor")


class EmploymentRecord(BaseModel):
    from_year: str = Field(default="", description="Start year of employment")
    to_year: str = Field(default="", description="End year of employment (or 'Present')")
    employer: str = Field(default="", description="Name of the employer/organization")
    positions_held: str = Field(default="", description="Position(s) held during this employment")


class RelevantProject(BaseModel):
    """A past assignment/project that illustrates the consultant's capability."""
    project_name: str = Field(default="", description="Name of the assignment or project")
    year: str = Field(default="", description="Year(s) of the assignment")
    location: str = Field(default="", description="Country or city where the work was performed")
    client: str = Field(default="", description="Client organization")
    main_project_features: str = Field(default="", description="Brief description of main project features")
    positions_held: str = Field(default="", description="Position held on this project")
    activities_performed: str = Field(default="", description="Detailed activities performed on this project")


class CVData(BaseModel):
    """Comprehensive CV data model covering all fields needed across donor formats."""

    personal_info: PersonalInfo = Field(default_factory=PersonalInfo)

    proposed_position: str = Field(
        default="",
        description="The position the consultant is being proposed for",
    )
    employer: str = Field(
        default="",
        description="Current or proposing employer/firm name",
    )

    education: list[Education] = Field(
        default_factory=list,
        description="Educational qualifications in reverse chronological order",
    )

    certifications: list[str] = Field(
        default_factory=list,
        description="Professional certifications or memberships in professional associations",
    )

    training: list[str] = Field(
        default_factory=list,
        description="Other relevant training courses, workshops, or programs",
    )

    publications: list[str] = Field(
        default_factory=list,
        description=(
            "Peer-reviewed papers, books, chapters, technical reports, and similar outputs; "
            "one entry per item as stated in the source (title, venue, year if given)"
        ),
    )

    countries_of_experience: list[str] = Field(
        default_factory=list,
        description="Countries where the consultant has worked (last ten years)",
    )

    languages: list[LanguageProficiency] = Field(
        default_factory=list,
        description="Languages with proficiency levels",
    )

    employment_record: list[EmploymentRecord] = Field(
        default_factory=list,
        description="Employment history in reverse chronological order",
    )

    detailed_tasks: list[str] = Field(
        default_factory=list,
        description="Detailed tasks to be performed under the proposed assignment",
    )

    relevant_projects: list[RelevantProject] = Field(
        default_factory=list,
        description="Past projects that best illustrate capability to handle the assigned tasks",
    )

    world_bank_affiliation: str = Field(
        default="",
        description="Details of any current or past World Bank Group employment/appointments",
    )
