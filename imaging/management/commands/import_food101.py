from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from audit.models import AuditLog
from audit.services import log_event
from imaging.models import Dataset, DatasetImage
from imaging.validators import validate_image_file

# Imports a folder of images into a Dataset. The folder must have one sub-folder per class:
#
#     food-101/images/
#         apple_pie/   1.jpg 2.jpg ...
#         pizza/       1.jpg 2.jpg ...
#
# Example:
#     python manage.py import_food101 /path/to/food-101/images --owner-email admin@gmail.com --dataset-name "food-101" --limit-per-class 100
#
# Running it again is safe: images that were already imported for a class are skipped.
# (Django management commands must be written as a class called Command — that is Django's rule.)


class Command(BaseCommand):
    help = "Import a Food-101 style folder (one sub-folder per class) into a Dataset."

    def add_arguments(self, parser):
        parser.add_argument('dataset_path', help="Folder that contains one sub-folder per class")
        parser.add_argument('--owner-email', required=True, help="Email of an existing user who will own the dataset")
        parser.add_argument('--dataset-name', default='food-101', help="Dataset name (created if it does not exist)")
        parser.add_argument('--description', default='Imported from Food-101.', help="Description for a new dataset")
        parser.add_argument('--limit-per-class', type=int, default=0, help="Max images per class (0 = all)")
        parser.add_argument('--no-validate', action='store_true', help="Skip checking each image (faster)")
        parser.add_argument('--dry-run', action='store_true', help="Only count what would be imported, save nothing")

    def handle(self, *args, **options):
        # ---- 1. Check the inputs ----
        root = Path(options['dataset_path']).expanduser()
        if not root.is_dir():
            raise CommandError(f"Not a directory: {root}")
        if (root / 'images').is_dir():          # allow pointing at food-101/ instead of food-101/images/
            root = root / 'images'

        owner = User.objects.filter(email__iexact=options['owner_email']).first()
        if owner is None:
            raise CommandError(f"No user with email '{options['owner_email']}'. Create one with: python manage.py createsuperuser")

        class_folders = sorted(folder for folder in root.iterdir() if folder.is_dir() and not folder.name.startswith('.'))
        if not class_folders:
            raise CommandError(f"No class sub-folders found in {root}.")

        limit = options['limit_per_class']
        dry_run = options['dry_run']
        validate = not options['no_validate']

        # ---- 2. Get or create the dataset ----
        if dry_run:
            dataset = Dataset.objects.filter(name=options['dataset_name']).first()
        else:
            dataset, created = Dataset.objects.get_or_create(
                name=options['dataset_name'],
                defaults={'description': options['description'], 'created_by': owner},
            )
        self.stdout.write(f"Importing {len(class_folders)} classes from {root}")

        # ---- 3. Copy the images, class by class ----
        imported = 0
        skipped_existing = 0
        invalid = 0

        for folder in class_folders:
            label = folder.name
            files = sorted(f for f in folder.iterdir()
                           if f.is_file() and f.suffix.lower() in settings.ALLOWED_IMAGE_EXTENSIONS)
            if limit:
                files = files[:limit]

            # Skip the images this class already has (so the command can be re-run).
            already_have = 0
            if dataset:
                already_have = DatasetImage.objects.filter(dataset=dataset, class_label=label).count()
            skipped_existing += min(already_have, len(files))
            files_to_import = files[already_have:]

            count_for_class = 0
            for path in files_to_import:
                if dry_run:
                    count_for_class += 1
                    continue
                try:
                    with open(path, 'rb') as f:
                        django_file = File(f, name=path.name)
                        if validate:
                            validate_image_file(django_file)
                        # Saves the file into media/datasets/... and creates the database row.
                        dataset_image = DatasetImage(dataset=dataset, class_label=label, uploaded_by=owner)
                        dataset_image.image.save(path.name, django_file, save=True)
                    count_for_class += 1
                except (ValidationError, OSError) as e:
                    invalid += 1
                    self.stderr.write(f"  skipped {label}/{path.name}: {e}")

            imported += count_for_class
            self.stdout.write(f"  {label:<28} +{count_for_class} (already had {already_have})")

        # ---- 4. Summary + audit log ----
        word = 'Would import' if dry_run else 'Imported'
        self.stdout.write(self.style.SUCCESS(
            f"{word} {imported} images ({skipped_existing} already present, {invalid} skipped as invalid)."))

        if not dry_run and imported > 0:
            log_event(AuditLog.EventType.IMAGE_UPLOADED, user=owner,
                      description=f"Bulk-imported {imported} images into dataset '{dataset.name}' via import_food101.",
                      metadata={'source': str(root), 'limit_per_class': limit, 'imported': imported,
                                'skipped_existing': skipped_existing, 'invalid': invalid},
                      reference_model='Dataset', reference_id=dataset.id)
            self.stdout.write(f"Dataset '{dataset.name}' now has {dataset.get_num_images()} images "
                              f"in {dataset.get_num_classes()} classes.")
