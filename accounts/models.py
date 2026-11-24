from django.db import models


class Branch(models.Model):
    branch_id = models.CharField(primary_key=True)
    region = models.CharField(blank=True, null=True)
    name = models.CharField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'branch'

    def __str__(self):
        return f"{self.branch_id} - {self.name}"


class PersonnelAccount(models.Model):
    personnel_id = models.CharField(primary_key=True)
    name = models.CharField(blank=True, null=True)
    role = models.CharField(blank=True, null=True)
    account_id = models.UUIDField()
    auth_user_id = models.UUIDField(blank=True, null=True)
    is_active = models.BooleanField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'personnel_account'

    def __str__(self):
        return f"{self.personnel_id} - {self.name} ({self.role})"


class PersonnelAssignment(models.Model):
    assignment_id = models.CharField(primary_key=True)
    personnel = models.ForeignKey(
        PersonnelAccount,
        models.DO_NOTHING,
        db_column='personnel_id',
        related_name='assignments',
        blank=True,
        null=True,
    )
    branch = models.ForeignKey(
        Branch,
        models.DO_NOTHING,
        db_column='branch_id',
        related_name='assignments',
        blank=True,
        null=True,
    )
    reports_to_assignment = models.ForeignKey(
        'self',
        models.DO_NOTHING,
        db_column='reports_to_assignment_id',
        related_name='subordinates',
        blank=True,
        null=True,
    )
    valid_from = models.DateField(blank=True, null=True)
    valid_to = models.DateField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'personnel_assignment'

    def __str__(self):
        return f"{self.assignment_id} ({self.personnel_id} -> {self.branch_id})"